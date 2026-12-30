"""Shared helpers for the agent grant routes: wire ids, grantee and view.

Source: openspec/changes/agent-granted-access/spec.md — Wire ids, the grantee
and the grant view have one implementation.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Final
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.agent_principal import AgentApiError, AgentPrincipal
from admin_api.services.grants import grant_wire_fields
from admin_api.utils.wire_ids import db_uuid_to_wire, wire_to_db_uuid

GRANT_ACTION_PATTERN: Final[str] = r"^[A-Za-z0-9_.:-]{1,64}$"
MIN_GRANT_TTL_SECONDS: Final[int] = 60
MAX_GRANT_TTL_SECONDS: Final[int] = 7_776_000

_CROCKFORD: Final[str] = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_HEX: Final[str] = "0123456789abcdefABCDEF"

_INVALID_TARGET_BODY: Final[dict[str, Any]] = {
    "code": "mintkey:invalid_target",
    "title": "Invalid grantee",
}

_AGENT_NOT_FOUND_BODY: Final[dict[str, Any]] = {
    "code": "mintkey:not_found",
    "title": "Agent not found",
}


def _invalid_target(reason: str) -> AgentApiError:
    """The 422 refusal for a grantee, with the reason that failed."""
    body = dict(_INVALID_TARGET_BODY)
    body["reason"] = reason
    return AgentApiError(422, body)


def decode_wire_id(value: object, prefix: str) -> str | None:
    """Return the dashed UUID text of ``<prefix>_<26 Crockford|32 hex>``.

    Anything else — a plain UUID, a wrong prefix, a wrong length, an invalid
    body or a non-string — reads as absent (``None``).
    """
    if not isinstance(value, str):
        return None
    marker = f"{prefix}_"
    if not value.startswith(marker):
        return None
    tail = value[len(marker):]
    if len(tail) == 26:
        if any(char not in _CROCKFORD for char in tail.upper()):
            return None
    elif len(tail) == 32:
        if any(char not in _HEX for char in tail):
            return None
    else:
        return None
    try:
        decoded = wire_to_db_uuid(value, prefix)
    except (TypeError, ValueError):
        return None
    try:
        return str(UUID(decoded))
    except (TypeError, ValueError):
        return None


async def require_grant_target(
    session: AsyncSession, principal: AgentPrincipal, agent_ref: object
) -> Any:
    """Return the active agent of the tenant named by ``agent_ref``.

    Refuses an undecodable id, the caller itself and an agent that is not
    active with 422 ``invalid_target``; an absent (or other-tenant) row is a
    404 ``not_found``.
    """
    decoded = decode_wire_id(agent_ref, "agent")
    if decoded is None:
        raise _invalid_target("invalid_id")
    if decoded == str(principal.agent_id):
        raise _invalid_target("self")

    result = await session.execute(
        text(
            "SELECT id, status FROM agents"
            " WHERE id = :agent_id AND tenant_id = :tenant_id"
        ),
        {"agent_id": decoded, "tenant_id": str(principal.tenant_id)},
    )
    row = result.fetchone()
    if row is None:
        raise AgentApiError(404, dict(_AGENT_NOT_FOUND_BODY))

    status = getattr(row, "status", None)
    if status != "active":
        raise _invalid_target("agent_not_active")
    return row


def _constraints_dict(value: Any) -> dict[str, Any]:
    """Parse a JSON text payload; a dict stays, anything else reads empty."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return {}
    if isinstance(value, dict):
        return value
    return {}


def grant_view(source: Any, now: datetime) -> dict[str, Any]:
    """Map a record or a list row to the ten keys of a grant view."""
    wire_id = getattr(source, "wire_id", None)
    if not wire_id:
        wire_id = db_uuid_to_wire(source.id, "perm")

    created_at = getattr(source, "created_at", None)
    view: dict[str, Any] = {
        "id": wire_id,
        "service_id": db_uuid_to_wire(source.service_id, "svc"),
        "agent_id": db_uuid_to_wire(source.agent_id, "agent"),
        "action": source.action,
        "constraints": _constraints_dict(getattr(source, "constraints", None)),
        "created_at": created_at.isoformat() if created_at is not None else None,
    }
    view.update(grant_wire_fields(source, now))
    return view
