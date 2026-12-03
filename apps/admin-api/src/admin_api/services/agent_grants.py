"""Shared helpers for the agent grant routes: wire ids, grantee and view.

Source: openspec/changes/agent-granted-access/spec.md — Wire ids, the grantee
and the grant view have one implementation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.agent_principal import AgentPrincipal


def decode_wire_id(value: object, prefix: str) -> str | None:
    raise NotImplementedError


async def require_grant_target(
    session: AsyncSession, principal: AgentPrincipal, agent_ref: object
) -> Any:
    raise NotImplementedError


def grant_view(source: Any, now: datetime) -> dict[str, Any]:
    raise NotImplementedError
