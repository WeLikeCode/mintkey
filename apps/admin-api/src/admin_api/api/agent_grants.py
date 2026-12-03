"""Agent grant routes (``/v1/agent/grants``).

Task 2.1 of agent-granted-access: the publisher create route. Later tasks add
the revoke and list routes.

Source: openspec/changes/agent-granted-access/spec.md — An owner gives
time-boxed access.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictInt, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.api.permissions import Constraints
from admin_api.auth.agent_principal import (
    AgentApiError,
    AgentPrincipal,
    require_publisher_principal,
)
from admin_api.db.deps import get_db_session
from admin_api.services.agent_grants import (
    GRANT_ACTION_PATTERN,
    MAX_GRANT_TTL_SECONDS,
    MIN_GRANT_TTL_SECONDS,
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
    grant_granted_audit_payload,
    write_grant,
)
from mintkey_models.audit import audit_emit
from mintkey_models.tenant_ctx import set_tenant_context

router = APIRouter(prefix="/grants")

_GRANT_CONFLICT_HINT = "Revoke the live grant before granting again."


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


async def _revoke_agent_grant(
    grant_id: str,
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Revoke one grant of an owned service (task 2.2; implemented below)."""
    raise NotImplementedError


async def _list_agent_grants(
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """List the live grants of an owned service (task 2.2; implemented below)."""
    raise NotImplementedError
