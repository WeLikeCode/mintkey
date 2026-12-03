"""The rules of agent access requests.

The request table, its states and the shared rules live here, so the agent
routes, the operator routes and the MCP tools answer the same way. Every
public function in this module sweeps the tenant's overdue requests first: a
request ends 72 hours after it was made, without a scheduler.

This step fills in the sweep, the view, the error type and
``create_access_request``; the remaining rules land with task 3.2.

Sources:
  - ``openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md``
    — Pending requests end after 72 hours; An agent asks for access to a service
  - ``openspec/changes/agent-access-requests/design.md`` — D1, D4, D5
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Final
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.services.agent_grants import decode_wire_id
from admin_api.services.grants import Grantor
from admin_api.utils.wire_ids import db_uuid_to_wire
from mintkey_models.audit import audit_emit

PENDING_WINDOW_SECONDS: Final[int] = 259_200


class AccessRequestError(Exception):
    """An access-request rule was refused; ``code`` and ``detail`` say why."""

    def __init__(
        self, status_code: int, code: str, title: str, **detail: Any
    ) -> None:
        super().__init__(title)
        self.status_code = status_code
        self.code = code
        self.title = title
        self.detail = detail


def _as_uuid(value: Any) -> UUID | None:
    """Return ``value`` as a UUID, or None when it is not one."""
    if isinstance(value, UUID):
        return value
    if isinstance(value, str):
        try:
            return UUID(value)
        except (TypeError, ValueError):
            return None
    return None


def _wire(value: Any, prefix: str) -> str | None:
    """Encode a DB uuid as a wire id; a missing value reads as null."""
    if value is None:
        return None
    try:
        return db_uuid_to_wire(value, prefix)
    except (TypeError, ValueError):
        return None


def _iso(value: Any) -> str | None:
    """Render a datetime as ISO text; anything else reads as null."""
    if isinstance(value, datetime):
        return value.isoformat()
    return None


def _decided_by_id(row: Any) -> str | None:
    """Render the decider in the form its type names."""
    value = getattr(row, "decided_by_id", None)
    if value is None:
        return None
    decided_by_type = getattr(row, "decided_by_type", None)
    if decided_by_type == "agent":
        return _wire(value, "agent")
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, str):
        return value
    return None


def access_request_view(row: Any) -> dict[str, Any]:
    """Map a stored request row to the view of the access-request routes."""
    actions = getattr(row, "actions", None)
    return {
        "id": _wire(getattr(row, "id", None), "areq"),
        "service_id": _wire(getattr(row, "service_id", None), "svc"),
        "service_slug": getattr(row, "service_slug", None),
        "service_name": getattr(row, "service_name", None),
        "requester_agent_id": _wire(
            getattr(row, "requester_agent_id", None), "agent"
        ),
        "requester_agent_name": getattr(row, "requester_agent_name", None),
        "actions": actions if actions is not None else [],
        "reason": getattr(row, "reason", None),
        "requested_ttl_seconds": getattr(
            row, "requested_ttl_seconds", None
        ),
        "status": getattr(row, "status", None),
        "decided_by_type": getattr(row, "decided_by_type", None),
        "decided_by_id": _decided_by_id(row),
        "decided_at": _iso(getattr(row, "decided_at", None)),
        "decision_note": getattr(row, "decision_note", None),
        "grant_id": _wire(getattr(row, "grant_id", None), "perm"),
        "created_at": _iso(getattr(row, "created_at", None)),
        "pending_until": _iso(getattr(row, "pending_until", None)),
    }


def approved_ttl_seconds(requested: int, approved: int | None, cap: int) -> int:
    """The smallest of the requested, the approved and the cap in seconds."""
    raise NotImplementedError


async def expire_pending_requests(
    session: AsyncSession, tenant_id: UUID, now: datetime
) -> int:
    """Expire the tenant's overdue pending requests and audit each one."""
    result = await session.execute(
        text(
            "UPDATE service_access_requests"
            " SET status = 'expired'"
            " WHERE tenant_id = :tid AND status = 'pending'"
            "   AND pending_until <= :now"
            " RETURNING id, service_id, requester_agent_id, actions,"
            "           pending_until"
        ),
        {"tid": str(tenant_id), "now": now},
    )
    rows = result.fetchall()
    for row in rows:
        request_id = getattr(row, "id", None)
        actions = getattr(row, "actions", None)
        action = actions[0] if actions else None
        await audit_emit(
            session=session,
            tenant_id=tenant_id,
            event_type="access_request.expired",
            actor_id=None,
            actor_type="system",
            target_id=_as_uuid(request_id),
            target_type="access_request",
            payload={
                "request_id": _wire(request_id, "areq"),
                "service_id": _wire(getattr(row, "service_id", None), "svc"),
                "requester_agent_id": _wire(
                    getattr(row, "requester_agent_id", None), "agent"
                ),
                "action": action,
                "pending_until": _iso(getattr(row, "pending_until", None)),
            },
        )
    return len(rows)


async def _resolve_service(
    session: AsyncSession, tenant_id: UUID, service_ref: str
) -> Any | None:
    """Resolve a ``svc_`` wire id or a slug among the tenant's services."""
    if service_ref.startswith("svc_"):
        service_id = decode_wire_id(service_ref, "svc")
        if service_id is None:
            raise AccessRequestError(
                422, "invalid_id", "Invalid id", field="service_id"
            )
        result = await session.execute(
            text(
                "SELECT id, tenant_id, slug, name, owner_agent_id, status"
                " FROM services"
                " WHERE id = :sid AND tenant_id = :tid"
            ),
            {"sid": service_id, "tid": str(tenant_id)},
        )
        return result.fetchone()

    result = await session.execute(
        text(
            "SELECT id, tenant_id, slug, name, owner_agent_id, status"
            " FROM services"
            " WHERE slug = :slug AND tenant_id = :tid"
        ),
        {"slug": service_ref, "tid": str(tenant_id)},
    )
    return result.fetchone()


async def _has_live_grant(
    session: AsyncSession,
    tenant_id: UUID,
    requester_agent_id: str,
    service_id: str,
    action: str,
    now: datetime,
) -> bool:
    """True when the requester already holds a live grant for the action."""
    result = await session.execute(
        text(
            "SELECT id FROM permission_grants"
            " WHERE tenant_id = :tid AND agent_id = :aid"
            "   AND service_id = :sid AND action = :action"
            "   AND (expires_at IS NULL OR expires_at > :now)"
            " LIMIT 1"
        ),
        {
            "tid": str(tenant_id),
            "aid": requester_agent_id,
            "sid": service_id,
            "action": action,
            "now": now,
        },
    )
    return result.fetchone() is not None


async def _pending_request_id(
    session: AsyncSession,
    tenant_id: UUID,
    requester_agent_id: str,
    service_id: str,
) -> str | None:
    """The requester's pending request for the service, as a wire id."""
    result = await session.execute(
        text(
            "SELECT id FROM service_access_requests"
            " WHERE tenant_id = :tid AND service_id = :sid"
            "   AND requester_agent_id = :aid AND status = 'pending'"
            " LIMIT 1"
        ),
        {
            "tid": str(tenant_id),
            "sid": service_id,
            "aid": requester_agent_id,
        },
    )
    row = result.fetchone()
    if row is None:
        return None
    return _wire(getattr(row, "id", None), "areq")


async def _requester_name(
    session: AsyncSession, tenant_id: UUID, requester_agent_id: str
) -> str | None:
    """The requester agent's name, or None when the row is absent."""
    result = await session.execute(
        text(
            "SELECT name FROM agents"
            " WHERE id = :aid AND tenant_id = :tid"
        ),
        {"aid": requester_agent_id, "tid": str(tenant_id)},
    )
    row = result.fetchone()
    if row is None:
        return None
    name = getattr(row, "name", None)
    return name if isinstance(name, str) else None


async def create_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    requester_agent_id: str,
    service_ref: str,
    action: str,
    ttl_seconds: int,
    reason: str | None,
    now: datetime,
) -> dict[str, Any]:
    """Create a pending request for a service of the caller's tenant."""
    await expire_pending_requests(session, tenant_id, now)

    service = await _resolve_service(session, tenant_id, service_ref)
    if service is None:
        raise AccessRequestError(404, "not_found", "Service not found")

    service_id = str(service.id)
    owner_agent_id = getattr(service, "owner_agent_id", None)
    if owner_agent_id is not None and str(owner_agent_id) == str(
        requester_agent_id
    ):
        raise AccessRequestError(
            422, "invalid_request", "Invalid request", reason="own_service"
        )

    if await _has_live_grant(
        session,
        tenant_id,
        requester_agent_id,
        service_id,
        action,
        now,
    ):
        raise AccessRequestError(409, "already_granted", "Already granted")

    pending_id = await _pending_request_id(
        session, tenant_id, requester_agent_id, service_id
    )
    if pending_id is not None:
        raise AccessRequestError(
            409,
            "request_pending",
            "Request pending",
            request_id=pending_id,
        )

    request_id = uuid4()
    pending_until = now + timedelta(seconds=PENDING_WINDOW_SECONDS)
    stripped_reason = reason.strip() if isinstance(reason, str) else None
    if not stripped_reason:
        stripped_reason = None

    try:
        result = await session.execute(
            text(
                "INSERT INTO service_access_requests"
                " (id, tenant_id, service_id, requester_agent_id, actions,"
                "  reason, requested_ttl_seconds, status, created_at,"
                "  pending_until)"
                " VALUES"
                " (:id, :tid, :service_id, :requester_agent_id,"
                "  CAST(:actions AS text[]), :reason, :requested_ttl_seconds,"
                "  :status, :created_at, :pending_until)"
                " RETURNING id, service_id, requester_agent_id, actions,"
                "  reason, requested_ttl_seconds, status, decided_by_type,"
                "  decided_by_id, decided_at, decision_note, grant_id,"
                "  created_at, pending_until"
            ),
            {
                "id": str(request_id),
                "tid": str(tenant_id),
                "service_id": service_id,
                "requester_agent_id": str(requester_agent_id),
                "actions": [action],
                "reason": stripped_reason,
                "requested_ttl_seconds": ttl_seconds,
                "status": "pending",
                "created_at": now,
                "pending_until": pending_until,
            },
        )
    except IntegrityError as exc:
        raise AccessRequestError(
            409, "request_pending", "Request pending"
        ) from exc

    row = result.fetchone()
    if row is None:  # pragma: no cover - INSERT ... RETURNING always answers
        raise AccessRequestError(409, "request_pending", "Request pending")

    await audit_emit(
        session=session,
        tenant_id=tenant_id,
        event_type="access_request.created",
        actor_id=_as_uuid(requester_agent_id),
        actor_type="agent",
        target_id=request_id,
        target_type="access_request",
        payload={
            "request_id": db_uuid_to_wire(request_id, "areq"),
            "service_id": _wire(service_id, "svc"),
            "requester_agent_id": _wire(requester_agent_id, "agent"),
            "action": action,
            "requested_ttl_seconds": ttl_seconds,
        },
    )

    view = access_request_view(row)
    view["service_slug"] = getattr(service, "slug", None)
    view["service_name"] = getattr(service, "name", None)
    if view["requester_agent_name"] is None:
        view["requester_agent_name"] = await _requester_name(
            session, tenant_id, requester_agent_id
        )
    return view


async def cancel_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    requester_agent_id: str,
    request_id: str,
    now: datetime,
) -> dict[str, Any]:
    """Cancel the caller's own pending request."""
    raise NotImplementedError


async def decide_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    request_id: str,
    decision: str,
    decider: Grantor,
    ttl_seconds: int | None,
    note: str | None,
    now: datetime,
) -> dict[str, Any]:
    """Approve or deny a pending request for a service the decider owns."""
    raise NotImplementedError


async def list_access_requests(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    now: datetime,
    requester_agent_id: str | None = None,
    owner_agent_id: str | None = None,
    service_ref: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List the tenant's requests, filtered by audience, service or status."""
    raise NotImplementedError


async def get_access_request(
    session: AsyncSession, *, tenant_id: UUID, request_id: str, now: datetime
) -> dict[str, Any]:
    """Return one request of the tenant or raise the not-found error."""
    raise NotImplementedError


def check_decision_ttl(value: object) -> int | None:
    """Check a decision's ``ttl_seconds``; None means "no approved TTL"."""
    raise NotImplementedError
