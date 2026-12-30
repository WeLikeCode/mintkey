"""Role registry: which tools an agent sees and may call."""

from __future__ import annotations

import logging
from typing import Any, Final
from uuid import UUID

from fastapi.responses import JSONResponse
from mintkey_models.audit import audit_emit
from mintkey_models.roles import normalize_role
from mintkey_models.tenant_ctx import set_tenant_context
from mcp_server.utils.wire_ids import db_uuid_to_wire, wire_to_db_uuid
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

ROLE_FORBIDDEN_RPC_CODE: Final[int] = -32003

CONSUMER_TOOLS: Final[frozenset[str]] = frozenset(
    {
        "mintkey_bootstrap",
        "mintkey_list_services",
        "mintkey_discover",
        "mintkey_describe_service",
        "mintkey_get_openapi",
        "mintkey_request_token",
        "secret_put",
        "secret_get",
        "secret_list",
        "secret_delete",
        "mintkey_request_access",
        "mintkey_list_my_access_requests",
        "mintkey_cancel_access_request",
    }
)

PUBLISHER_TOOLS: Final[frozenset[str]] = CONSUMER_TOOLS | frozenset(
    {
        "mintkey_service_create",
        "mintkey_service_update",
        "mintkey_service_set_credential",
        "mintkey_list_my_services",
        "mintkey_grant_access",
        "mintkey_revoke_access",
        "mintkey_list_service_grants",
        "mintkey_list_incoming_access_requests",
        "mintkey_decide_access_request",
    }
)


def agent_role(agent_ctx: dict[str, Any] | None) -> str:
    """Return the caller's role, defaulting to ``consumer``."""
    return normalize_role((agent_ctx or {}).get("role"))


def tool_allowed(role: str, tool_name: str) -> bool:
    """Tell whether ``role`` may call ``tool_name``; unknown roles are consumers."""
    if role == "publisher":
        return tool_name in PUBLISHER_TOOLS
    return tool_name in CONSUMER_TOOLS


def _tenant_uuid(agent_ctx: dict[str, Any]) -> UUID:
    raw = agent_ctx.get("tenant_id")
    if isinstance(raw, UUID):
        return raw
    if raw is not None:
        try:
            return UUID(str(raw))
        except (TypeError, ValueError):
            pass
    return UUID(int=0)


def _agent_uuid(agent_ctx: dict[str, Any]) -> UUID | None:
    """Return the caller's agent id as a UUID, accepting raw UUIDs or wire ids."""
    raw = agent_ctx.get("agent_id")
    if isinstance(raw, UUID):
        return raw
    if raw is None:
        return None
    text = str(raw)
    if text.startswith("agent_"):
        try:
            text = wire_to_db_uuid(text, "agent")
        except ValueError:
            return None
    try:
        return UUID(text)
    except (TypeError, ValueError):
        return None


async def enforce_tool_role(
    session: AsyncSession,
    agent_ctx: dict[str, Any],
    tool_name: str,
) -> JSONResponse | None:
    """Return None when the tool is allowed, else a 403 and an audit event."""
    role = agent_role(agent_ctx)
    if tool_allowed(role, tool_name):
        return None

    tenant_id = _tenant_uuid(agent_ctx)
    agent_id = _agent_uuid(agent_ctx)
    agent_wire_id = (
        db_uuid_to_wire(agent_id, "agent")
        if agent_id is not None
        else agent_ctx.get("agent_id")
    )
    payload = {
        "agent_id": agent_wire_id,
        "role": role,
        "operation": tool_name,
    }
    try:
        await set_tenant_context(session, tenant_id)
        await audit_emit(
            session=session,
            tenant_id=tenant_id,
            event_type="agent.operation.denied",
            actor_id=agent_id,
            actor_type="agent",
            target_id=agent_id,
            target_type="agent",
            payload=payload,
        )
    except Exception:
        logger.warning(
            "failed to record agent.operation.denied for %s", tool_name,
            exc_info=True,
        )

    return JSONResponse(
        status_code=403,
        content={
            "code": "mintkey:role_forbidden",
            "title": "Role not allowed",
            "tool": tool_name,
            "role": role,
            "required_role": "publisher",
            "hint": (
                f"The tool {tool_name} is only available to agents with the "
                "publisher role. Ask an operator to make this agent a publisher."
            ),
        },
    )
