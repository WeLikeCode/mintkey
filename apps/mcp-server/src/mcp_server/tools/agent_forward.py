"""Shared helpers for the agent-facing MCP tools.

Source: openspec/changes/agent-granted-access/design.md D11, D13.
"""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession


async def guard_agent_tool(
    session: AsyncSession,
    agent_ctx: dict[str, Any] | None,
    tool_name: str,
) -> JSONResponse | None:
    """Refuse a call without a context or with a role that may not use the tool."""
    raise NotImplementedError


async def forward_agent_call(
    request: Request,
    method: str,
    path: str,
    json_body: dict[str, Any] | None = None,
) -> JSONResponse:
    """Forward the caller's key to admin-api and relay its answer."""
    raise NotImplementedError


def invalid_params(detail: str) -> JSONResponse:
    """Answer 422 with the agent-facing invalid-parameters body."""
    raise NotImplementedError


def matches_pattern(value: object, pattern: str) -> bool:
    """Tell whether a string fully matches ``pattern`` and is not only dots."""
    raise NotImplementedError
