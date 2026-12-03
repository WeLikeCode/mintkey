"""The rules of agent access requests.

Red stubs for task 3.1 of ``agent-access-requests``. The bodies land in the
green step; this module only fixes the names and signatures the rules tests
import.

Sources:
  - ``openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md``
    — Pending requests end after 72 hours; An agent asks for access to a service
  - ``openspec/changes/agent-access-requests/design.md`` — D1, D4, D5
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.services.grants import Grantor


class AccessRequestError(Exception):
    """An access-request rule was refused; ``code`` and ``detail`` say why."""

    pass


def access_request_view(row: Any) -> dict[str, Any]:
    """Map a stored request row to the view of the access-request routes."""
    raise NotImplementedError


def approved_ttl_seconds(requested: int, approved: int | None, cap: int) -> int:
    """The smallest of the requested, the approved and the cap in seconds."""
    raise NotImplementedError


async def expire_pending_requests(
    session: AsyncSession, tenant_id: UUID, now: datetime
) -> int:
    """Expire the tenant's overdue pending requests and audit each one."""
    raise NotImplementedError


async def create_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    requester_agent_id: str,
    service_ref: str,
    action: str,
    ttl_seconds: int,
    reason: str | None,
    now: datetime,
) -> dict[str, Any]:
    """Create a pending request for a service of the caller's tenant."""
    raise NotImplementedError


async def cancel_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    requester_agent_id: str,
    request_id: str,
    now: datetime,
) -> dict[str, Any]:
    """Cancel the caller's own pending request."""
    raise NotImplementedError


async def decide_access_request(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    request_id: str,
    decision: str,
    decider: Grantor,
    ttl_seconds: int | None,
    note: str | None,
    now: datetime,
) -> dict[str, Any]:
    """Approve or deny a pending request for a service the decider owns."""
    raise NotImplementedError


async def list_access_requests(
    session: AsyncSession,
    *,
    tenant_id: UUID,
    now: datetime,
    requester_agent_id: str | None = None,
    owner_agent_id: str | None = None,
    service_ref: str | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    """List the tenant's requests, filtered by audience, service or status."""
    raise NotImplementedError


async def get_access_request(
    session: AsyncSession, *, tenant_id: UUID, request_id: str, now: datetime
) -> dict[str, Any]:
    """Return one request of the tenant or raise the not-found error."""
    raise NotImplementedError
