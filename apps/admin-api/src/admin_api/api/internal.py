"""
Internal endpoints consumed by other Mintkey services (not operator-facing).

POST /v1/internal/validate-agent-key  — called by MCP Server to validate an
    agent API key.  Uses constant-time Argon2id verify.  Returns identical
    body for all failure modes to prevent agent enumeration.

POST /v1/internal/proxy-hit  — called by Egress Proxy to record a proxy.hit
    audit event.  Accepts optional api-key fields for the classical-key branch
    (auth_method, api_key_id, key_fingerprint, used_at) — Req 8.7, 10.5.

POST /v1/internal/audit/emit  — generic audit-emit endpoint consumed by broker
    (token.issued) and proxy-plugin (proxy.hit, proxy.error, token.exchanged)
    via their async WAL queue.  Accepts the auditq.Event wire shape and calls
    audit_emit().
    Authenticated by X-Mintkey-Service-Token (any registered service token).
    Rate-limited to MINTKEY_AUDIT_EMIT_RATE_LIMIT_RPS per service-token bucket
    (default 100 req/s) — #26.

Source: ADR-0009; Req 6 AC1, AC2; ADR-0017.5; long-lived-api-keys task 7.5;
        #22 async audit emission; #26 rate limiting.
"""
from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from threading import Lock
from time import monotonic
from typing import Any, Optional
from uuid import UUID

import argon2
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.internal import DUMMY_HASH
from admin_api.db.deps import get_db_session
from admin_api.services.audit_emit_rate_limiter import (
    AuditEmitRateLimiter,
    get_rate_limiter,
    token_log_id,
)
from mintkey_models.audit import audit_emit
from mintkey_models.roles import normalize_role
from mintkey_models.tenant_ctx import set_tenant_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/internal")

_ph = argon2.PasswordHasher()

# Bound the number of Argon2id verifies running concurrently.
#
# The verify is offloaded off the event loop (asyncio.to_thread) so validations
# no longer serialise — but each Argon2id verify allocates memory_cost bytes
# (64 MiB at the default/most-common parameters, and the amount is fixed by the
# *stored hash*, not by this process). Unbounded concurrency therefore turns a
# burst of N validations into N * 64 MiB of simultaneous allocation, which OOM-
# kills a memory-capped container. This semaphore caps peak memory at
# roughly (concurrency * memory_cost) while still allowing that many verifies to
# run truly in parallel across the thread pool. Size the container's memory
# limit accordingly (concurrency * ~64 MiB + base RSS). Default 4 → ~256 MiB of
# hashing headroom; tune via MINTKEY_AGENT_KEY_VERIFY_CONCURRENCY.
_VERIFY_CONCURRENCY = max(1, int(os.getenv("MINTKEY_AGENT_KEY_VERIFY_CONCURRENCY", "4")))
_verify_semaphore = asyncio.Semaphore(_VERIFY_CONCURRENCY)

# The capacity a verify uses for the current request. The internal endpoint
# leaves it unset and uses the shared semaphore above; the agent routes set it
# to their own capacity so a burst on /v1/agent/ cannot occupy the internal
# endpoint's slots (feedback FB-001).
_verify_capacity: ContextVar[asyncio.Semaphore | None] = ContextVar(
    "mintkey_agent_key_verify_capacity", default=None
)

# True when the caller already holds a slot of the capacity for this request.
# The agent routes acquire their slot before opening any session, so the
# shared key check must not acquire it a second time (feedback FB-006).
_capacity_already_held: ContextVar[bool] = ContextVar(
    "mintkey_agent_key_capacity_already_held", default=False
)


async def _verify_argon2(stored_hash: str, secret: str) -> None:
    """Run an Argon2id verify off the event loop, memory-bounded by a semaphore.

    Raises the same exceptions as argon2.PasswordHasher.verify
    (e.g. VerifyMismatchError) so callers keep their existing error handling.
    """
    capacity = _verify_capacity.get()
    if capacity is None:
        capacity = _verify_semaphore
    if _capacity_already_held.get():
        # The agent route took its slot before opening the key-check session;
        # acquiring again here would count one request against two slots.
        await asyncio.to_thread(_ph.verify, stored_hash, secret)
        return
    async with capacity:
        await asyncio.to_thread(_ph.verify, stored_hash, secret)


@contextmanager
def verify_capacity_scope(
    capacity: asyncio.Semaphore, *, held: bool = False
) -> Iterator[None]:
    """Make ``capacity`` the verify capacity for the current request.

    The agent principal uses this to run the shared key check under the agent
    routes' own bounded semaphore, never the internal endpoint's
    (feedback FB-001). When ``held`` is true the caller has already acquired a
    slot of ``capacity`` for this request, so the verify leaves it alone
    (feedback FB-006).
    """
    token = _verify_capacity.set(capacity)
    held_token = _capacity_already_held.set(held)
    try:
        yield
    finally:
        _capacity_already_held.reset(held_token)
        _verify_capacity.reset(token)

INVALID_KEY_RESPONSE: dict[str, object] = {
    "type": "https://mintkey.internal/errors/invalid-agent-key",
    "title": "Invalid agent key",
    "status": 401,
    "mintkey:code": "mintkey:invalid_agent_key",
}

VERIFY_UNAVAILABLE_RESPONSE: dict[str, object] = {
    "mintkey:code": "mintkey:verify_unavailable",
}


# ---------------------------------------------------------------------------
# Expiry-audit throttle — at most one audit event per agent per 60 s
# ---------------------------------------------------------------------------


class _ExpiredAuditThrottle:
    _WINDOW_SEC = 60.0

    def __init__(self) -> None:
        self._last: dict[str, float] = {}
        self._lock = Lock()

    def should_emit(self, agent_id: str) -> bool:
        with self._lock:
            t = monotonic()
            last = self._last.get(agent_id, 0.0)
            if t - last < self._WINDOW_SEC:
                return False
            self._last[agent_id] = t
            if len(self._last) > 10000:
                cutoff = t - self._WINDOW_SEC
                self._last = {k: v for k, v in self._last.items() if v >= cutoff}
            return True


_expired_throttle = _ExpiredAuditThrottle()


def now_utc() -> datetime:
    from datetime import datetime as _dt, timezone as _tz
    return _dt.now(_tz.utc)


class ValidateAgentKeyRequest(BaseModel):
    api_key: str  # The mk_agent_-prefixed plaintext key


@router.post("/validate-agent-key")
async def validate_agent_key(
    body: ValidateAgentKeyRequest,
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """
    Validate an agent API key for the MCP Server.

    Lookup is by fingerprint (sha256[:8]) to avoid full-table scan.
    Argon2id verify always runs — against the stored hash for known agents,
    against DUMMY_HASH for unknown ones — so timing is equalized across all
    failure modes (ADR-0017.5).

    Returns {agent_id, tenant_id, status, role} on success, 401 on any failure.

    The lookup, the Argon2id verify and the status/expiry branches live in
    ``check_agent_key`` so the agent principal dependency can share them; this
    endpoint issues no statement of its own.

    Source: ADR-0009; Req 6 AC1, AC2; ADR-0017.5.
    """
    row, response = await check_agent_key(session, body.api_key)
    if response is not None:
        return response

    assert row is not None
    return JSONResponse(
        status_code=200,
        content={
            "agent_id": str(row.id),
            "tenant_id": str(row.tenant_id),
            "status": row.status,
            "role": normalize_role(getattr(row, "role", None)),
        },
    )


# ---------------------------------------------------------------------------
# proxy.hit — Egress Proxy audit emission (Task 7.5; Req 8.7, 10.5)
# ---------------------------------------------------------------------------


class ProxyHitRequest(BaseModel):
    service_id: str
    status_code: int
    method: str
    path_template: str
    latency_ms: int
    tenant_id: Optional[str] = None
    # Classical-key extension (ADR-0018; Req 8.7, 10.5)
    auth_method: Optional[str] = None   # "api_key" | "brokered_jwt"
    api_key_id: Optional[str] = None
    key_fingerprint: Optional[str] = None
    used_at: Optional[datetime] = None


@router.post("/proxy-hit")
async def proxy_hit(
    body: ProxyHitRequest,
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """
    Record a proxy.hit audit event from the Egress Proxy.

    When auth_method=="api_key" and used_at is present, also updates
    service_api_keys.last_used_at (greatest(existing, used_at)) — Req 10.5.

    Source: long-lived-api-keys task 7.5; Req 8.7; 10.5; ADR-0014.7.
    """
    tid_str = body.tenant_id
    try:
        tenant_uuid = UUID(tid_str) if tid_str else None
    except (ValueError, TypeError):
        tenant_uuid = None

    if tenant_uuid:
        await set_tenant_context(session, tenant_uuid)

    payload: dict[str, Any] = {
        "service_id": body.service_id,
        "status_code": body.status_code,
        "method": body.method,
        "path_template": body.path_template,
        "latency_ms": body.latency_ms,
    }
    if body.auth_method:
        payload["auth_method"] = body.auth_method
    if body.api_key_id:
        payload["api_key_id"] = body.api_key_id
    if body.key_fingerprint:
        payload["key_fingerprint"] = body.key_fingerprint
    if body.used_at:
        payload["used_at"] = body.used_at.isoformat()

    if tenant_uuid:
        await audit_emit(
            session=session,
            tenant_id=tenant_uuid,
            event_type="proxy.hit",
            actor_id=None,
            actor_type="proxy",
            target_id=uuid.uuid4(),
            target_type="proxy_request",
            payload=payload,
        )

        # Update last_used_at for classical-key requests (Req 10.5)
        if body.auth_method == "api_key" and body.api_key_id and body.used_at:
            await session.execute(
                text(
                    "UPDATE service_api_keys"
                    " SET last_used_at = GREATEST(last_used_at, :used_at)"
                    " WHERE id = :kid AND tenant_id = :tid"
                ),
                {
                    "used_at": body.used_at,
                    "kid": body.api_key_id,
                    "tid": str(tenant_uuid),
                },
            )

    return JSONResponse(status_code=200, content={"status": "ok"})


# ---------------------------------------------------------------------------
# audit/emit — generic async audit-event ingress (#22)
# ---------------------------------------------------------------------------
# Allowed event types for this endpoint (broker + proxy-plugin events).
# Admin-api's own events go through audit_emit() directly in their handlers.
_ALLOWED_EVENT_TYPES = frozenset(
    {
        "token.issued",
        "token.exchanged",
        "proxy.hit",
        "proxy.error",
        "proxy.aud_mismatch_rejected",
    }
)

# Registered service tokens that may call this endpoint.
# We accept any of the known service-to-service secrets so broker and
# proxy-plugin can both use the same endpoint without sharing a token.
_SERVICE_TOKEN_VARS = [
    "MINTKEY_BROKER_SERVICE_TOKEN",
    "MINTKEY_PROXY_SERVICE_TOKEN",
    "MINTKEY_MCP_SERVICE_TOKEN",
]


def _get_allowed_service_tokens() -> set[str]:
    """Return the set of non-empty service tokens from environment variables."""
    import os
    return {
        t for var in _SERVICE_TOKEN_VARS
        if (t := os.getenv(var, ""))
    }


class AuditEmitRequest(BaseModel):
    event_type: str
    tenant_id: str
    actor_id: Optional[str] = None
    actor_type: str = "system"
    target_id: Optional[str] = None
    target_type: Optional[str] = None
    payload: dict[str, Any] = {}


@router.post("/audit/emit")
async def audit_emit_endpoint(
    request: Request,
    body: AuditEmitRequest,
    session: AsyncSession = Depends(get_db_session, scope="function"),
    _rate_limiter: AuditEmitRateLimiter = Depends(get_rate_limiter),
) -> JSONResponse:
    """
    Generic audit-event ingress for broker and proxy-plugin async queues.

    Accepts the auditq.Event wire shape (Go struct).  Authenticates via
    X-Mintkey-Service-Token.  Validates event_type against the allowlist and
    delegates to audit_emit() which serialises via the per-tenant advisory lock
    (hash chain safe for concurrent callers).

    Rate-limited at MINTKEY_AUDIT_EMIT_RATE_LIMIT_RPS req/s per service-token
    bucket (default 100).  The rate check runs after authentication so that
    unauthenticated callers still receive 401, not 429 (#26).

    Cross-tenant scope check (Option Y, #22-redux S-SEC-1):
    Service tokens identify a trusted system service, not a tenant.  Before
    inserting, we verify that the event's actor_id actually belongs to the
    claimed tenant_id — otherwise a compromised service token could forge
    audit events into any tenant's hash chain.
    - If actor_id is a UUID, SELECT from agents + operators (platform_admin_view
      so RLS does not hide cross-tenant mismatches).
    - If actor_id is null / "system" / empty (system-emitted events), the event
      is allowed but logged at WARN for auditability.
    - Mismatch → 403 {"mintkey:code": "aud_mismatch_rejected"}.

    Source: #22; #22-redux; ADR-0014.7; S-SEC-1; #26.
    """
    import logging as _logging

    _log = _logging.getLogger("admin_api.internal.audit_emit")

    # Authenticate: any known service token is accepted.
    svc_token = request.headers.get("X-Mintkey-Service-Token", "")
    allowed = _get_allowed_service_tokens()
    if not svc_token or svc_token not in allowed:
        return JSONResponse(status_code=401, content={"mintkey:code": "unauthenticated"})

    # Rate-limit: per-service-token bucket (MINTKEY_AUDIT_EMIT_RATE_LIMIT_RPS).
    # Runs after auth so unauthenticated requests still receive 401, not 429.
    if not await _rate_limiter.try_acquire(svc_token):
        _log.warning(
            "audit_emit rate limit exceeded: token_id=%s",
            token_log_id(svc_token),
        )
        return JSONResponse(
            status_code=429,
            headers={"Retry-After": "1"},
            content={
                "mintkey:code": "rate_limited",
                "title": "audit_emit rate limit exceeded",
            },
        )

    # Validate event type.
    if body.event_type not in _ALLOWED_EVENT_TYPES:
        return JSONResponse(
            status_code=422,
            content={
                "mintkey:code": "invalid_event_type",
                "title": f"event_type '{body.event_type}' not in allowlist",
            },
        )

    # Parse tenant_id.
    try:
        tenant_uuid = UUID(body.tenant_id)
    except (ValueError, TypeError):
        return JSONResponse(
            status_code=422,
            content={"mintkey:code": "invalid_tenant_id"},
        )

    # Parse actor_id.
    actor_uuid: Optional[UUID] = None
    if body.actor_id and body.actor_id.lower() not in ("", "system", "null"):
        try:
            actor_uuid = UUID(body.actor_id)
        except (ValueError, TypeError):
            actor_uuid = None

    # Cross-tenant scope check (Option Y — #22-redux S-SEC-1).
    # Uses platform_admin_view to bypass RLS so we see all tenants and can
    # detect cross-tenant mismatches rather than getting a false negative.
    if actor_uuid is not None:
        await session.execute(
            text(
                "SELECT set_config('app.current_tenant', '00000000-0000-0000-0000-000000000000', true),"
                "       set_config('app.platform_admin_view', 'on', true)"
            )
        )
        # Check agents first, then operators.
        agent_row = await session.execute(
            text("SELECT tenant_id FROM agents WHERE id = :actor_id"),
            {"actor_id": str(actor_uuid)},
        )
        actor_row = agent_row.fetchone()
        if actor_row is None:
            op_row = await session.execute(
                text("SELECT tenant_id FROM operators WHERE id = :actor_id"),
                {"actor_id": str(actor_uuid)},
            )
            actor_row = op_row.fetchone()

        if actor_row is None:
            # actor_id not found in any table — reject to prevent phantom inserts.
            _log.warning(
                "audit_emit rejected: actor_id=%s not found in agents or operators "
                "(event_type=%s tenant_id=%s)",
                actor_uuid, body.event_type, tenant_uuid,
            )
            return JSONResponse(
                status_code=403,
                content={
                    "mintkey:code": "aud_mismatch_rejected",
                    "title": "actor_id not found",
                },
            )

        actor_tenant = UUID(str(actor_row[0]))
        if actor_tenant != tenant_uuid:
            _log.warning(
                "audit_emit cross-tenant forgery attempt rejected: "
                "actor_id=%s belongs to tenant=%s but event claims tenant=%s "
                "(event_type=%s)",
                actor_uuid, actor_tenant, tenant_uuid, body.event_type,
            )
            return JSONResponse(
                status_code=403,
                content={
                    "mintkey:code": "aud_mismatch_rejected",
                    "title": "actor_id does not belong to the claimed tenant_id",
                },
            )
    else:
        # System / null actor — allowed but logged for auditability.
        _log.info(
            "audit_emit system event: event_type=%s tenant_id=%s actor_id=%r",
            body.event_type, tenant_uuid, body.actor_id,
        )

    await set_tenant_context(session, tenant_uuid)

    target_uuid: Optional[UUID] = None
    if body.target_id:
        try:
            target_uuid = UUID(body.target_id)
        except (ValueError, TypeError):
            target_uuid = None

    await audit_emit(
        session=session,
        tenant_id=tenant_uuid,
        event_type=body.event_type,
        actor_id=actor_uuid,
        actor_type=body.actor_type,
        target_id=target_uuid,
        target_type=body.target_type,
        payload=body.payload,
    )

    return JSONResponse(status_code=200, content={"status": "ok"})


async def check_agent_key(
    session: AsyncSession, api_key: str
) -> tuple[Any | None, JSONResponse | None]:
    """
    Check an agent API key in the session given and return ``(row, None)`` on
    success or ``(None, response)`` with the answer ``validate-agent-key`` gives.

    The caller owns the session and closes it. It is the only function that
    turns the platform view on for a key check, and only in this session.
    """
    # Compute fingerprint — same algorithm as agents.py _generate_agent_api_key
    fingerprint = hashlib.sha256(api_key.encode()).digest()[:8].hex()

    # Enable cross-tenant lookup. PostgreSQL does not short-circuit OR in RLS
    # USING clauses, so ''::uuid throws even when platform_admin_view='on'.
    # Set a sentinel UUID so the cast is valid, then enable platform_admin_view.
    # Pattern mirrors proxy.py._proxy_call and auth/internal.py.
    # ADR-0016.3 — platform_admin_view is the correct escape hatch here.
    await session.execute(
        text(
            "SELECT set_config('app.current_tenant', '00000000-0000-0000-0000-000000000000', true),"
            "       set_config('app.platform_admin_view', 'on', true)"
        )
    )

    result = await session.execute(
        text(
            "SELECT id, tenant_id, api_key_hash, status, role, api_key_expires_at, api_key_fingerprint"
            " FROM agents WHERE api_key_fingerprint = :fp"
        ),
        {"fp": fingerprint},
    )
    row = result.fetchone()

    if row is None:
        # Equalize timing against DUMMY_HASH — ADR-0017.5.
        # Verify off the event loop (see _verify_argon2): the hash is CPU-bound
        # (~0.6-0.9s at time_cost=3/64MB) and argon2-cffi releases the GIL while
        # hashing, so running it inline serialises all concurrent validations
        # and blows the callers' timeouts under a startup burst. Offloading keeps
        # the loop free; the semaphore keeps peak memory bounded.
        try:
            await _verify_argon2(DUMMY_HASH, api_key)
        except Exception:
            pass
        return None, JSONResponse(status_code=401, content=INVALID_KEY_RESPONSE)

    # Argon2 verify MUST run BEFORE expiry check — timing equalisation ADR-0017.5.
    # Offloaded off the event loop (see _verify_argon2 / the DUMMY_HASH branch)
    # so the loop stays free and concurrent validations do not serialise.
    try:
        await _verify_argon2(row.api_key_hash, api_key)
    except (VerificationError, InvalidHashError):
        return None, JSONResponse(status_code=401, content=INVALID_KEY_RESPONSE)
    except Exception as exc:
        logger.warning("validate-agent-key: verify failed (%s)", type(exc).__name__)
        return None, JSONResponse(status_code=503, content=VERIFY_UNAVAILABLE_RESPONSE)

    if row.status != "active":
        # Revoked/suspended — same body as any other failure (Req 6 AC2)
        return None, JSONResponse(status_code=401, content=INVALID_KEY_RESPONSE)

    # Expiry check AFTER argon2 verify — preserves timing equalisation (ADR-0017.5)
    if row.api_key_expires_at is not None and now_utc() > row.api_key_expires_at:
        if _expired_throttle.should_emit(str(row.id)):
            await audit_emit(
                session=session,
                tenant_id=UUID(str(row.tenant_id)),
                event_type="agent.api_key_expired",
                actor_id=None,
                actor_type="system",
                target_id=row.id,
                target_type="agent",
                payload={
                    "agent_id": str(row.id),
                    "api_key_fingerprint": row.api_key_fingerprint,
                    "expired_at": row.api_key_expires_at.isoformat(),
                },
            )
        return None, JSONResponse(status_code=401, content={
            "type": "https://mintkey.internal/errors/agent-key-expired",
            "title": "API key expired",
            "status": 401,
            "mintkey:code": "agent_api_key_expired",
            "hint": (
                f"This agent's API key expired on {row.api_key_expires_at.isoformat()}. "
                "Operator must rotate the key via the admin UI Rotate Key action."
            ),
        })

    return row, None
