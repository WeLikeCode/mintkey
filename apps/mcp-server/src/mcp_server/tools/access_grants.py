"""
MCP publisher grant tools — REST half.

Three routes forward the caller's own agent key to the admin-api grant routes
of ``agent-granted-access``:

  POST /v1/tools/grant_access          -> POST /v1/agent/grants
  POST /v1/tools/revoke_access         -> POST /v1/agent/grants/<grant>/revoke
  GET  /v1/tools/list_service_grants   -> GET  /v1/agent/grants?service_id=<id>

Every route checks the caller's context and role with ``guard_agent_tool``
before it reads its arguments, refuses a malformed argument with an
``invalid_params`` 422, and then forwards with ``forward_agent_call``.

Source: openspec/changes/agent-granted-access/specs/agent-grant-tools/spec.md;
        design.md D1, D11, D13, D14.
"""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_server.db.session import get_db_session
from mcp_server.tools.agent_forward import (
    forward_agent_call,
    guard_agent_tool,
    invalid_params,
    matches_pattern,
)
from mcp_server.tools.discovery import get_agent_context

router = APIRouter(prefix="/v1/tools")

_SERVICE_ID_PATTERN = r"^[A-Za-z0-9_.-]{1,128}$"
_AGENT_ID_PATTERN = r"^agent_[0-9A-Za-z]{26,32}$"
_GRANT_ID_PATTERN = r"^perm_[0-9A-Za-z]{26,32}$"
_ACTION_PATTERN = r"^[A-Za-z0-9_.:-]{1,64}$"

_GRANT_REQUIRED = ("service_id", "agent_id", "ttl_seconds")
_GRANT_OPTIONAL = ("action", "constraints")


def _check_keys(
    arguments: dict[str, Any],
    required: tuple[str, ...],
    optional: tuple[str, ...],
) -> JSONResponse | None:
    """Refuse a missing required argument or an unknown one."""
    for name in required:
        if name not in arguments:
            return invalid_params(f"missing argument {name}")

    allowed = set(required) | set(optional)
    for name in arguments:
        if name not in allowed:
            return invalid_params(f"unknown argument {name}")
    return None


def _is_integer(value: object) -> bool:
    """Tell whether ``value`` is an integer; a boolean is not one."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_grant(arguments: Any) -> JSONResponse | None:
    """Check the grant body before anything is forwarded."""
    if not isinstance(arguments, dict):
        return invalid_params(f"missing argument {_GRANT_REQUIRED[0]}")

    refusal = _check_keys(arguments, _GRANT_REQUIRED, _GRANT_OPTIONAL)
    if refusal is not None:
        return refusal

    if not matches_pattern(arguments["service_id"], _SERVICE_ID_PATTERN):
        return invalid_params("invalid service_id")
    if not matches_pattern(arguments["agent_id"], _AGENT_ID_PATTERN):
        return invalid_params("invalid agent_id")
    if not _is_integer(arguments["ttl_seconds"]):
        return invalid_params("invalid ttl_seconds")
    if "action" in arguments and not matches_pattern(
        arguments["action"], _ACTION_PATTERN
    ):
        return invalid_params("invalid action")
    if "constraints" in arguments and not isinstance(arguments["constraints"], dict):
        return invalid_params("invalid constraints")
    return None


def _validate_grant_id(arguments: Any) -> tuple[str, JSONResponse | None]:
    """Return the checked ``grant_id`` or the refusal for it."""
    if not isinstance(arguments, dict):
        return "", invalid_params("missing argument grant_id")

    refusal = _check_keys(arguments, ("grant_id",), ())
    if refusal is not None:
        return "", refusal

    grant_id = arguments["grant_id"]
    if not matches_pattern(grant_id, _GRANT_ID_PATTERN):
        return "", invalid_params("invalid grant_id")
    return str(grant_id), None


def _validate_service_id(arguments: Any) -> tuple[str, JSONResponse | None]:
    """Return the checked ``service_id`` or the refusal for it."""
    if not isinstance(arguments, dict):
        return "", invalid_params("missing argument service_id")

    refusal = _check_keys(arguments, ("service_id",), ())
    if refusal is not None:
        return "", refusal

    service_id = arguments["service_id"]
    if not matches_pattern(service_id, _SERVICE_ID_PATTERN):
        return "", invalid_params("invalid service_id")
    return str(service_id), None


@router.post("/grant_access")
async def grant_access(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward a grant request for the calling publisher agent."""
    refusal = await guard_agent_tool(session, agent_ctx, "mintkey_grant_access")
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}
    invalid = _validate_grant(arguments)
    if invalid is not None:
        return invalid

    return await forward_agent_call(
        request, "POST", "/v1/agent/grants", arguments
    )


@router.post("/revoke_access")
async def revoke_access(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward a revoke request for the calling publisher agent."""
    refusal = await guard_agent_tool(session, agent_ctx, "mintkey_revoke_access")
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}
    grant_id, invalid = _validate_grant_id(arguments)
    if invalid is not None:
        return invalid

    path = f"/v1/agent/grants/{quote(grant_id, safe='')}/revoke"
    return await forward_agent_call(request, "POST", path)


@router.get("/list_service_grants")
async def list_service_grants(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward a live-grant list request for the calling publisher agent."""
    refusal = await guard_agent_tool(
        session, agent_ctx, "mintkey_list_service_grants"
    )
    if refusal is not None:
        return refusal

    service_id, invalid = _validate_service_id(dict(request.query_params))
    if invalid is not None:
        return invalid

    path = f"/v1/agent/grants?service_id={quote(service_id, safe='')}"
    return await forward_agent_call(request, "GET", path)
