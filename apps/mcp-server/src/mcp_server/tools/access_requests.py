"""
MCP access-request tools — REST half.

Five routes forward the caller's own agent key to the admin-api access-request
routes of ``agent-access-requests``:

  POST /v1/tools/request_access          -> POST /v1/agent/access-requests
  GET  /v1/tools/list_my_access_requests -> GET  /v1/agent/access-requests
  POST /v1/tools/cancel_access_request   -> POST /v1/agent/access-requests/<id>/cancel
  GET  /v1/tools/list_incoming_access_requests
                                         -> GET  /v1/agent/incoming-access-requests
  POST /v1/tools/decide_access_request   -> POST /v1/agent/incoming-access-requests/<id>/decision

Every route checks the caller's context and role with ``guard_agent_tool``
before it reads its arguments, refuses a malformed argument with an
``invalid_params`` 422, and then forwards with ``forward_agent_call``.

Source: openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md
  — The request tools reach the routes with the caller's key;
  design.md D1, D4, D5, D6.
"""
from __future__ import annotations

from typing import Any, Final
from urllib.parse import quote, urlencode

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

_SERVICE_ID_PATTERN: Final = r"^[A-Za-z0-9_.-]{1,128}$"
_REQUEST_ID_PATTERN: Final = r"^areq_[0-9A-Za-z]{26,32}$"
_ACTION_PATTERN: Final = r"^[A-Za-z0-9_.:-]{1,64}$"
_STATUSES: Final = frozenset(
    {"pending", "approved", "denied", "cancelled", "expired", "all"}
)
_MAX_TEXT: Final = 500


def is_valid_status(value: object) -> bool:
    """Tell whether ``value`` is one of the five statuses or ``all``."""
    return isinstance(value, str) and value in _STATUSES


def _is_integer(value: object) -> bool:
    """Tell whether ``value`` is an integer; a boolean is not one."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_text(value: object) -> bool:
    """Tell whether ``value`` is a string of at most 500 characters."""
    return isinstance(value, str) and len(value) <= _MAX_TEXT


def _check_keys(
    arguments: dict[str, Any],
    required: tuple[str, ...],
    optional: tuple[str, ...],
) -> str | None:
    """Return the refusal for a missing required argument or an unknown one."""
    for name in required:
        if name not in arguments:
            return f"missing argument {name}"

    allowed = set(required) | set(optional)
    for name in arguments:
        if name not in allowed:
            return f"unknown argument {name}"
    return None


def _validate_request_access(arguments: Any) -> str | None:
    """Check the create body before anything is forwarded."""
    if not isinstance(arguments, dict):
        return "missing argument service_id"

    refusal = _check_keys(
        arguments, ("service_id", "ttl_seconds"), ("action", "reason")
    )
    if refusal is not None:
        return refusal

    if not matches_pattern(arguments["service_id"], _SERVICE_ID_PATTERN):
        return "invalid service_id"
    if not _is_integer(arguments["ttl_seconds"]):
        return "invalid ttl_seconds"
    if "action" in arguments and not matches_pattern(
        arguments["action"], _ACTION_PATTERN
    ):
        return "invalid action"
    if "reason" in arguments and not _is_text(arguments["reason"]):
        return "invalid reason"
    return None


def _validate_list_my(arguments: Any) -> str | None:
    """Check the own-request list query before anything is forwarded."""
    if not isinstance(arguments, dict):
        return "invalid status"

    refusal = _check_keys(arguments, (), ("status",))
    if refusal is not None:
        return refusal

    if "status" in arguments and not is_valid_status(arguments["status"]):
        return "invalid status"
    return None


def _validate_cancel(arguments: Any) -> str | None:
    """Check the cancel body before anything is forwarded."""
    if not isinstance(arguments, dict):
        return "missing argument request_id"

    refusal = _check_keys(arguments, ("request_id",), ())
    if refusal is not None:
        return refusal

    if not matches_pattern(arguments["request_id"], _REQUEST_ID_PATTERN):
        return "invalid request_id"
    return None


def _validate_list_incoming(arguments: Any) -> str | None:
    """Check the incoming-request list query before anything is forwarded."""
    if not isinstance(arguments, dict):
        return "invalid status"

    refusal = _check_keys(arguments, (), ("status", "service_id"))
    if refusal is not None:
        return refusal

    if "status" in arguments and not is_valid_status(arguments["status"]):
        return "invalid status"
    if "service_id" in arguments and not matches_pattern(
        arguments["service_id"], _SERVICE_ID_PATTERN
    ):
        return "invalid service_id"
    return None


def _validate_decide(arguments: Any) -> str | None:
    """Check the decision body before anything is forwarded."""
    if not isinstance(arguments, dict):
        return "missing argument request_id"

    refusal = _check_keys(
        arguments,
        ("request_id", "decision"),
        ("ttl_seconds", "note"),
    )
    if refusal is not None:
        return refusal

    if not matches_pattern(arguments["request_id"], _REQUEST_ID_PATTERN):
        return "invalid request_id"
    if arguments["decision"] not in ("approve", "deny"):
        return "invalid decision"
    if "ttl_seconds" in arguments and not _is_integer(arguments["ttl_seconds"]):
        return "invalid ttl_seconds"
    if "note" in arguments and not _is_text(arguments["note"]):
        return "invalid note"
    return None


_VALIDATORS = {
    "mintkey_request_access": _validate_request_access,
    "mintkey_list_my_access_requests": _validate_list_my,
    "mintkey_cancel_access_request": _validate_cancel,
    "mintkey_list_incoming_access_requests": _validate_list_incoming,
    "mintkey_decide_access_request": _validate_decide,
}


def validate_tool_arguments(tool_name: str, arguments: Any) -> str | None:
    """Return the refusal detail for a tool's arguments, or None when valid."""
    validator = _VALIDATORS.get(tool_name)
    if validator is None:
        return None
    return validator(arguments)


def _query(params: dict[str, str]) -> str:
    """Return the percent-encoded query string for the given arguments."""
    return f"?{urlencode(params)}" if params else ""


@router.post("/request_access")
async def request_access(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward an access request for the calling agent."""
    refusal = await guard_agent_tool(session, agent_ctx, "mintkey_request_access")
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}
    invalid = _validate_request_access(arguments)
    if invalid is not None:
        return invalid_params(invalid)

    return await forward_agent_call(
        request, "POST", "/v1/agent/access-requests", arguments
    )


@router.get("/list_my_access_requests")
async def list_my_access_requests(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward the caller's own-request list."""
    refusal = await guard_agent_tool(
        session, agent_ctx, "mintkey_list_my_access_requests"
    )
    if refusal is not None:
        return refusal

    arguments = dict(request.query_params)
    invalid = _validate_list_my(arguments)
    if invalid is not None:
        return invalid_params(invalid)

    params: dict[str, str] = {}
    if "status" in arguments:
        params["status"] = arguments["status"]
    path = f"/v1/agent/access-requests{_query(params)}"
    return await forward_agent_call(request, "GET", path)


@router.post("/cancel_access_request")
async def cancel_access_request(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward the cancellation of the caller's own pending request."""
    refusal = await guard_agent_tool(
        session, agent_ctx, "mintkey_cancel_access_request"
    )
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}
    invalid = _validate_cancel(arguments)
    if invalid is not None:
        return invalid_params(invalid)

    request_id = quote(str(arguments["request_id"]), safe="")
    path = f"/v1/agent/access-requests/{request_id}/cancel"
    return await forward_agent_call(request, "POST", path)


@router.get("/list_incoming_access_requests")
async def list_incoming_access_requests(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward the incoming-request list of the caller's owned services."""
    refusal = await guard_agent_tool(
        session, agent_ctx, "mintkey_list_incoming_access_requests"
    )
    if refusal is not None:
        return refusal

    arguments = dict(request.query_params)
    invalid = _validate_list_incoming(arguments)
    if invalid is not None:
        return invalid_params(invalid)

    params: dict[str, str] = {}
    if "status" in arguments:
        params["status"] = arguments["status"]
    if "service_id" in arguments:
        params["service_id"] = arguments["service_id"]
    path = f"/v1/agent/incoming-access-requests{_query(params)}"
    return await forward_agent_call(request, "GET", path)


@router.post("/decide_access_request")
async def decide_access_request(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Forward a decision on a request for a service the caller owns."""
    refusal = await guard_agent_tool(
        session, agent_ctx, "mintkey_decide_access_request"
    )
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}
    invalid = _validate_decide(arguments)
    if invalid is not None:
        return invalid_params(invalid)

    request_id = quote(str(arguments["request_id"]), safe="")
    body = {
        name: arguments[name]
        for name in ("decision", "ttl_seconds", "note")
        if name in arguments
    }
    path = f"/v1/agent/incoming-access-requests/{request_id}/decision"
    return await forward_agent_call(request, "POST", path, body)
