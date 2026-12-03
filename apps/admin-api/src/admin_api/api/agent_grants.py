"""Agent grant routes (``/v1/agent/grants``).

Task 2.1 of agent-granted-access: the publisher create route. Task 2.2 adds
the revoke and list routes.

Source: openspec/changes/agent-granted-access/spec.md — An owner gives
time-boxed access; An owner revokes any grant of its service; An owner lists
the live grants of its service.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Final

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictInt, field_validator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.api.permissions import Constraints
from admin_api.auth.agent_principal import (
    AgentApiError,
    AgentPrincipal,
    require_publisher_principal,
)
from admin_api.changes.publisher import notify_change
from admin_api.db.deps import get_db_session
from admin_api.services.agent_grants import (
    GRANT_ACTION_PATTERN,
    MAX_GRANT_TTL_SECONDS,
    MIN_GRANT_TTL_SECONDS,
    decode_wire_id,
    grant_view,
    require_grant_target,
)
from admin_api.services.agent_publishing import (
    parse_agent_body,
    require_owned_service,
)
from admin_api.services.grant_expiry import (
    GRANTOR_AGENT,
    REASON_EXPIRES_AT_TOO_FAR,
    GrantExpiryError,
    agent_grant_max_ttl_seconds,
)
from admin_api.services.grants import (
    GrantConflict,
    Grantor,
    delete_grant,
    grant_granted_audit_payload,
    grant_revoked_audit_payload,
    grant_revoked_notify_payload,
    write_grant,
)
from admin_api.utils.wire_ids import db_uuid_to_wire
from mintkey_models.audit import audit_emit
from mintkey_models.tenant_ctx import set_tenant_context

router = APIRouter(prefix="/grants")

_GRANT_CONFLICT_HINT = "Revoke the live grant before granting again."

_GRANT_NOT_FOUND_BODY: Final[dict[str, Any]] = {
    "code": "mintkey:not_found",
    "title": "Grant not found",
}

_INVALID_GRANT_ID_BODY: Final[dict[str, Any]] = {
    "code": "mintkey:invalid_id",
    "title": "Invalid id",
    "field": "grant_id",
}

_MISSING_SERVICE_ID_BODY: Final[dict[str, Any]] = {
    "code": "mintkey:validation_failed",
    "title": "Invalid request body",
    "field": "service_id",
}


class AgentGrantCreate(BaseModel):
    """The create body: the declared fields only, extra keys refused."""

    model_config = ConfigDict(extra="forbid")

    service_id: str
    agent_id: str
    ttl_seconds: StrictInt
    action: str = "call"
    constraints: Constraints | None = None

    @field_validator("ttl_seconds")
    @classmethod
    def _validate_ttl(cls, value: int) -> int:
        if not MIN_GRANT_TTL_SECONDS <= value <= MAX_GRANT_TTL_SECONDS:
            raise ValueError("ttl_seconds is out of range")
        return value

    @field_validator("action")
    @classmethod
    def _validate_action(cls, value: str) -> str:
        if re.fullmatch(GRANT_ACTION_PATTERN, value) is None:
            raise ValueError("action does not match the required pattern")
        return value


def _expiry_error_body(reason: str) -> dict[str, Any]:
    """The 422 body of a refused expiry, with the cap for ``too_far``."""
    body: dict[str, Any] = {
        "code": "mintkey:invalid_expires_at",
        "title": "Invalid expires_at",
        "reason": reason,
    }
    if reason == REASON_EXPIRES_AT_TOO_FAR:
        body["max_ttl_seconds"] = agent_grant_max_ttl_seconds()
    return body


@router.post("")
async def create_agent_grant(
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Give an active agent of the tenant time-boxed access to an owned service."""
    body = await parse_agent_body(request, AgentGrantCreate)

    await set_tenant_context(session, principal.tenant_id)
    service = await require_owned_service(session, principal, body.service_id)
    target = await require_grant_target(session, principal, body.agent_id)

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(seconds=body.ttl_seconds)
    constraints = (
        body.constraints.model_dump(exclude_none=True)
        if body.constraints is not None
        else {}
    )

    try:
        record = await write_grant(
            session,
            tenant_id=principal.tenant_id,
            agent_id=str(target.id),
            service_id=str(service.id),
            action=body.action,
            constraints=constraints,
            expires_at=expires_at,
            grantor=Grantor(GRANTOR_AGENT, str(principal.agent_id)),
            now=now,
        )
    except GrantExpiryError as exc:
        raise AgentApiError(422, _expiry_error_body(exc.reason)) from exc
    except GrantConflict as exc:
        raise AgentApiError(
            409,
            {
                "code": "mintkey:grant_conflict",
                "title": "Grant conflict",
                "hint": _GRANT_CONFLICT_HINT,
            },
        ) from exc

    if record.created:
        await audit_emit(
            session=session,
            tenant_id=principal.tenant_id,
            event_type="agent.permission.granted",
            actor_id=principal.agent_id,
            actor_type="agent",
            target_id=uuid.UUID(record.id),
            target_type="permission",
            payload=grant_granted_audit_payload(record),
        )

    return JSONResponse(
        status_code=201 if record.created else 200,
        content=grant_view(record, now),
    )


@router.post("/{grant_id}/revoke")
async def revoke_agent_grant(
    grant_id: str,
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Revoke any grant of an owned service, whoever gave it (design D8).

    The id is decoded first (422 ``invalid_id`` otherwise), the tenant context
    is set before the route's first statement, and the grant's service is
    resolved through ``require_owned_service`` with its ``svc_`` wire id, so
    only the owner of that service may revoke. A ``delete_grant`` of None is
    a 404 with nothing written.
    """
    db_id = decode_wire_id(grant_id, "perm")
    if db_id is None:
        raise AgentApiError(422, dict(_INVALID_GRANT_ID_BODY))

    await set_tenant_context(session, principal.tenant_id)

    result = await session.execute(
        text(
            "SELECT service_id FROM permission_grants"
            " WHERE id = :pid AND tenant_id = :tid"
        ),
        {"pid": db_id, "tid": str(principal.tenant_id)},
    )
    row = result.fetchone()
    if row is None:
        raise AgentApiError(404, dict(_GRANT_NOT_FOUND_BODY))

    await require_owned_service(
        session, principal, db_uuid_to_wire(row.service_id, "svc")
    )

    now = datetime.now(timezone.utc)
    record = await delete_grant(
        session, tenant_id=principal.tenant_id, grant_id=db_id
    )
    if record is None:
        raise AgentApiError(404, dict(_GRANT_NOT_FOUND_BODY))

    await audit_emit(
        session=session,
        tenant_id=principal.tenant_id,
        event_type="agent.permission.revoked",
        actor_id=principal.agent_id,
        actor_type="agent",
        target_id=uuid.UUID(record.id),
        target_type="permission",
        payload=grant_revoked_audit_payload(
            record, Grantor(GRANTOR_AGENT, str(principal.agent_id))
        ),
    )
    await notify_change(
        session,
        "mintkey:agent",
        grant_revoked_notify_payload(principal.tenant_id, record, now),
    )
    return JSONResponse(
        status_code=200,
        content={"id": record.wire_id, "revoked": True},
    )


@router.get("")
async def list_agent_grants(
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """List the live grants of an owned service (design D10).

    ``service_id`` comes from the query string (422 when missing); the SELECT
    keeps only grants whose expiry is open or in the future, pinned to the
    tenant and the service, ordered by ``created_at``; each view carries the
    grantee's ``agent_name`` from the joined ``agents`` row.
    """
    service_ref = request.query_params.get("service_id")
    if not service_ref:
        raise AgentApiError(422, dict(_MISSING_SERVICE_ID_BODY))

    await set_tenant_context(session, principal.tenant_id)
    service = await require_owned_service(session, principal, service_ref)

    now = datetime.now(timezone.utc)
    result = await session.execute(
        text(
            "SELECT g.id, g.service_id, g.agent_id, g.action, g.constraints,"
            " g.expires_at, g.grantor_type, g.grantor_id, g.created_at, a.name"
            " FROM permission_grants g"
            " JOIN agents a ON a.id = g.agent_id AND a.tenant_id = g.tenant_id"
            " WHERE g.tenant_id = :tid AND g.service_id = :sid"
            "   AND (expires_at IS NULL OR expires_at > now())"
            " ORDER BY g.created_at"
        ),
        {"tid": str(principal.tenant_id), "sid": str(service.id)},
    )
    rows = result.fetchall()
    grants = [{**grant_view(row, now), "agent_name": row.name} for row in rows]
    return JSONResponse(
        status_code=200,
        content={
            "service_id": db_uuid_to_wire(service.id, "svc"),
            "grants": grants,
        },
    )
