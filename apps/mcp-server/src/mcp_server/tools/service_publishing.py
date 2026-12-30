"""
MCP publisher service tools — REST half.

Four routes forward the caller's own agent key to the admin-api routes of
``agent-service-routes``:

  POST /v1/tools/service_create          -> POST  /v1/agent/services
  POST /v1/tools/service_update          -> PATCH /v1/agent/services/<id>
  POST /v1/tools/service_set_credential  -> PUT   /v1/agent/services/<id>/credential
  GET  /v1/tools/list_my_services        -> GET   /v1/agent/services

The key a tool forwards is the key the middleware validated. Arguments are
checked before anything is forwarded, and a detail names arguments only — a
credential value must never reach a response body or a log line.

Source: openspec/changes/agent-service-tools/design.md D4, D5.
"""
from __future__ import annotations

import re
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.auth.agent_key import agent_key_from_request
from mcp_server.db.session import get_db_session
from mcp_server.policy.roles import enforce_tool_role
from mcp_server.tools.discovery import get_agent_context

router = APIRouter(prefix="/v1/tools")

_SERVICE_ID_RE = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")

_AUTH_REQUIRED = {"code": "mintkey:auth_required", "title": "Agent key required"}
_INVALID_PARAMS_TITLE = "Invalid parameters"
_ADMIN_UNAVAILABLE = {
    "code": "mintkey:admin_api_unavailable",
    "title": "Admin API unavailable",
}


def _invalid_params(detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "code": "mintkey:invalid_params",
            "title": _INVALID_PARAMS_TITLE,
            "detail": detail,
        },
    )


def _validate_arguments(
    arguments: Any,
    required: tuple[str, ...],
    optional: tuple[str, ...],
    *,
    check_service_id: bool,
) -> JSONResponse | None:
    """Check required keys, unknown keys and (where relevant) ``service_id``."""
    if not isinstance(arguments, dict):
        if required:
            return _invalid_params(f"missing argument {required[0]}")
        arguments = {}

    for name in required:
        if name not in arguments:
            return _invalid_params(f"missing argument {name}")

    allowed = set(required) | set(optional)
    for name in arguments:
        if name not in allowed:
            return _invalid_params(f"unknown argument {name}")

    if check_service_id:
        service_id = arguments["service_id"]
        if (
            not isinstance(service_id, str)
            or _SERVICE_ID_RE.fullmatch(service_id) is None
            or set(service_id) == {"."}
        ):
            return _invalid_params("invalid service_id")

    return None


async def _forward(
    method: str,
    path: str,
    api_key: str,
    body: dict[str, Any] | None,
) -> JSONResponse:
    """Forward to admin-api, relaying a below-500 answer and turning the rest into 502."""
    try:
        response = await AdminApiClient().agent_request(
            method, path, api_key, json=body
        )
    except Exception:
        return JSONResponse(status_code=502, content=_ADMIN_UNAVAILABLE)

    if response.status_code >= 500:
        return JSONResponse(status_code=502, content=_ADMIN_UNAVAILABLE)

    try:
        content = response.json()
    except Exception:
        content = {}
    if not isinstance(content, dict):
        content = {}
    return JSONResponse(status_code=response.status_code, content=content)


async def _handle(
    request: Request,
    session: AsyncSession,
    agent_ctx: dict[str, Any] | None,
    tool_name: str,
    *,
    required: tuple[str, ...],
    optional: tuple[str, ...],
    check_service_id: bool,
    method: str,
    admin_path: str,
    keep_service_id_in_body: bool,
    path_suffix: str = "",
) -> JSONResponse:
    """The shared shape of the four routes: auth, role, arguments, forward."""
    if agent_ctx is None:
        return JSONResponse(status_code=401, content=_AUTH_REQUIRED)

    api_key = agent_key_from_request(request)
    if api_key is None:
        return JSONResponse(status_code=401, content=_AUTH_REQUIRED)

    refusal = await enforce_tool_role(session, agent_ctx, tool_name)
    if refusal is not None:
        return refusal

    try:
        arguments = await request.json()
    except Exception:
        arguments = {}

    invalid = _validate_arguments(
        arguments,
        required,
        optional,
        check_service_id=check_service_id,
    )
    if invalid is not None:
        return invalid

    body: dict[str, Any] | None = None
    if method != "GET":
        body = {
            key: value
            for key, value in arguments.items()
            if keep_service_id_in_body or key != "service_id"
        }

    path = admin_path
    if check_service_id:
        path = (
            f"{admin_path}/{quote(str(arguments['service_id']), safe='')}"
            f"{path_suffix}"
        )

    return await _forward(method, path, api_key, body)


@router.post("/service_create")
async def service_create(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Create a service for the calling publisher agent."""
    return await _handle(
        request,
        session,
        agent_ctx,
        "mintkey_service_create",
        required=("name", "base_url", "auth_scheme"),
        optional=("display_name", "description", "openapi_url"),
        check_service_id=False,
        method="POST",
        admin_path="/v1/agent/services",
        keep_service_id_in_body=True,
    )


@router.post("/service_update")
async def service_update(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Update one of the calling publisher agent's services."""
    return await _handle(
        request,
        session,
        agent_ctx,
        "mintkey_service_update",
        required=("service_id",),
        optional=("base_url", "auth_scheme", "display_name", "description", "openapi_url"),
        check_service_id=True,
        method="PATCH",
        admin_path="/v1/agent/services",
        keep_service_id_in_body=False,
    )


@router.post("/service_set_credential")
async def service_set_credential(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """Write a credential for one of the calling publisher agent's services."""
    return await _handle(
        request,
        session,
        agent_ctx,
        "mintkey_service_set_credential",
        required=("service_id", "value"),
        optional=("header_name", "query_param"),
        check_service_id=True,
        method="PUT",
        admin_path="/v1/agent/services",
        keep_service_id_in_body=False,
        path_suffix="/credential",
    )


@router.get("/list_my_services")
async def list_my_services(
    request: Request,
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: dict[str, Any] | None = Depends(get_agent_context),
) -> JSONResponse:
    """List the calling publisher agent's services."""
    return await _handle(
        request,
        session,
        agent_ctx,
        "mintkey_list_my_services",
        required=(),
        optional=(),
        check_service_id=False,
        method="GET",
        admin_path="/v1/agent/services",
        keep_service_id_in_body=True,
    )
