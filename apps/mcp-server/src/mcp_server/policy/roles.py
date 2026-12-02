"""Role registry: which tools an agent sees and may call."""

from __future__ import annotations

from typing import Any

from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession


def agent_role(agent_ctx: dict[str, Any] | None) -> str:
    raise NotImplementedError


def tool_allowed(role: str, tool_name: str) -> bool:
    raise NotImplementedError


async def enforce_tool_role(
    session: AsyncSession,
    agent_ctx: dict[str, Any],
    tool_name: str,
) -> JSONResponse | None:
    raise NotImplementedError
