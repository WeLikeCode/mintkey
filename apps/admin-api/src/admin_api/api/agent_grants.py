"""Agent grant routes (``/v1/agent/grants``).

Task 2.1 of agent-granted-access: the publisher create route. Later tasks add
the revoke and list routes.

Source: openspec/changes/agent-granted-access/spec.md — An owner gives
time-boxed access.
"""

from __future__ import annotations

from fastapi import Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.agent_principal import AgentPrincipal, require_publisher_principal
from admin_api.db.deps import get_db_session


async def create_agent_grant(
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    raise NotImplementedError
