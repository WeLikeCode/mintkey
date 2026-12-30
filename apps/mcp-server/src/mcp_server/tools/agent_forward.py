"""Shared helpers for the agent-facing MCP tools.

Every agent tool repeats the same steps: refuse a call without a key or with a
role that may not use the tool, then forward the caller's key to admin-api and
relay the answer, mapping an unreachable or failing admin-api to 502.

Source: openspec/changes/agent-granted-access/design.md D11, D13.
"""

from __future__ import annotations

import re
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.auth.agent_key import agent_key_from_request
from mcp_server.policy.roles import enforce_tool_role

_AUTH_REQUIRED = {"code": "mintkey:auth_required", "title": "Agent key required"}
_INVALID_PARAMS_TITLE = "Invalid parameters"
_ADMIN_UNAVAILABLE = {
    "code": "mintkey:admin_api_unavailable",
    "title": "Admin API unavailable",
}


async def guard_agent_tool(
    session: AsyncSession,
    agent_ctx: dict[str, Any] | None,
    tool_name: str,
) -> JSONResponse | None:
    """Refuse a call without a context or with a role that may not use the tool."""
    if agent_ctx is None:
        return JSONResponse(status_code=401, content=_AUTH_REQUIRED)
    return await enforce_tool_role(session, agent_ctx, tool_name)


async def forward_agent_call(
    request: Request,
    method: str,
    path: str,
    json_body: dict[str, Any] | None = None,
) -> JSONResponse:
    """Forward the caller's key to admin-api and relay its answer."""
    api_key = agent_key_from_request(request)
    if api_key is None:
        return JSONResponse(status_code=401, content=_AUTH_REQUIRED)

    try:
        response = await AdminApiClient().agent_request(
            method, path, api_key, json=json_body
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


def invalid_params(detail: str) -> JSONResponse:
    """Answer 422 with the agent-facing invalid-parameters body."""
    return JSONResponse(
        status_code=422,
        content={
            "code": "mintkey:invalid_params",
            "title": _INVALID_PARAMS_TITLE,
            "detail": detail,
        },
    )


def matches_pattern(value: object, pattern: str) -> bool:
    """Tell whether a string fully matches ``pattern`` and is not only dots."""
    if not isinstance(value, str):
        return False
    if set(value) == {"."}:
        return False
    return re.fullmatch(pattern, value) is not None
