"""Unit tests: wire ids, the grantee and the grant view have one implementation.

Task 1.1 of agent-granted-access. The three scenarios of the requirement decide:

  1. ``decode_wire_id`` accepts the canonical 26-character Crockford form and
     the legacy 32-hex form of an id, and returns None for anything else;
  2. ``require_grant_target`` returns an active agent of the caller's tenant,
     and refuses the caller itself, an undecodable id, an absent row and an
     agent that is not active;
  3. ``grant_view`` maps a record or a list row to the ten grant keys, with
     wire ids, parsed constraints and the expiry fields of ``grant_wire_fields``.

The fake session answers the agent SELECT by substring and records every
statement, so a test can read the tenant it bound.

Sources:
  - `openspec/changes/agent-granted-access/spec.md` — Wire ids, the grantee
    and the grant view have one implementation
  - `openspec/changes/agent-granted-access/design.md` — D7, D9, D12
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.auth.agent_principal import AgentApiError, AgentPrincipal  # noqa: E402
from admin_api.services.agent_grants import (  # noqa: E402
    decode_wire_id,
    grant_view,
    require_grant_target,
)
from admin_api.services.grants import GrantRecord  # noqa: E402
from admin_api.utils.wire_ids import db_uuid_to_wire  # noqa: E402

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-0000000000a1")
TARGET_ID = UUID("00000000-0000-0000-0000-0000000000a2")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000b1")

NOW = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
CONSTRAINTS = {"rate_limit": {"requests_per_second": 10, "burst": 20}}

VIEW_KEYS = {
    "id",
    "service_id",
    "agent_id",
    "action",
    "constraints",
    "expires_at",
    "expired",
    "grantor_type",
    "grantor_id",
    "created_at",
}


class _Result:
    """The slice of a SQLAlchemy result the helper reads."""

    def __init__(self, row: Any | None) -> None:
        self._row = row

    def fetchone(self) -> Any | None:
        return self._row

    def fetchall(self) -> list[Any]:
        return [] if self._row is None else [self._row]


class _RecordingSession:
    """Record every statement and answer the agent SELECT with one row or none."""

    def __init__(self, row: Any | None) -> None:
        self.row = row
        self.statements: list[tuple[str, Any]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        self.statements.append((" ".join(str(statement).split()), params))
        if "agents" in str(statement).lower():
            return _Result(self.row)
        return _Result(None)


def _principal() -> AgentPrincipal:
    return AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="publisher")


def _param_values(params: Any) -> list[Any]:
    if params is None:
        return []
    if isinstance(params, dict):
        return list(params.values())
    if isinstance(params, (list, tuple)):
        return list(params)
    return [params]


def _binds_tenant(session: _RecordingSession) -> bool:
    """True when a statement bound the principal's tenant value."""
    for _sql, params in session.statements:
        values = _param_values(params)
        if TENANT_ID in values or str(TENANT_ID) in values:
            return True
    return False


async def _refusal(
    session: _RecordingSession, agent_ref: object
) -> AgentApiError:
    with pytest.raises(AgentApiError) as caught:
        await require_grant_target(session, _principal(), agent_ref)
    return caught.value


# ---------------------------------------------------------------------------
# C-71d57180 — decoding wire ids
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-71d57180")
def test_C_71d57180_decode_wire_id_accepts_both_forms_and_refuses_the_rest() -> None:
    canonical = db_uuid_to_wire(AGENT_ID, "agent")
    hex_form = "agent_" + AGENT_ID.hex
    dashed = str(AGENT_ID)

    assert canonical.startswith("agent_")
    assert len(canonical) == len("agent_") + 26
    assert len(hex_form) == len("agent_") + 32

    assert decode_wire_id(canonical, "agent") == dashed
    assert decode_wire_id(hex_form, "agent") == dashed

    # Anything that is not "<prefix>_<26 Crockford|32 hex>" reads as absent.
    assert decode_wire_id(dashed, "agent") is None
    assert decode_wire_id("svc_" + canonical[len("agent_"):], "agent") is None
    assert decode_wire_id("agent_" + "A" * 25, "agent") is None
    assert decode_wire_id(None, "agent") is None


# ---------------------------------------------------------------------------
# C-adb593c3 — grantee checks
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-adb593c3")
@pytest.mark.asyncio
async def test_C_adb593c3_require_grant_target_returns_active_and_refuses_others() -> None:
    active_row = SimpleNamespace(id=TARGET_ID, status="active")
    active_session = _RecordingSession(active_row)

    returned = await require_grant_target(
        active_session, _principal(), db_uuid_to_wire(TARGET_ID, "agent")
    )

    assert returned is active_row
    assert _binds_tenant(active_session)

    self_refusal = await _refusal(
        _RecordingSession(None), db_uuid_to_wire(AGENT_ID, "agent")
    )
    assert self_refusal.status_code == 422
    assert self_refusal.body == {
        "code": "mintkey:invalid_target",
        "title": "Invalid grantee",
        "reason": "self",
    }

    invalid_refusal = await _refusal(_RecordingSession(None), "agent_xyz")
    assert invalid_refusal.status_code == 422
    assert invalid_refusal.body == {
        "code": "mintkey:invalid_target",
        "title": "Invalid grantee",
        "reason": "invalid_id",
    }

    missing_session = _RecordingSession(None)
    missing_refusal = await _refusal(
        missing_session, db_uuid_to_wire(TARGET_ID, "agent")
    )
    assert missing_refusal.status_code == 404
    assert missing_refusal.body == {
        "code": "mintkey:not_found",
        "title": "Agent not found",
    }
    assert _binds_tenant(missing_session)

    revoked_row = SimpleNamespace(id=TARGET_ID, status="revoked")
    revoked_session = _RecordingSession(revoked_row)
    revoked_refusal = await _refusal(
        revoked_session, db_uuid_to_wire(TARGET_ID, "agent")
    )
    assert revoked_refusal.status_code == 422
    assert revoked_refusal.body == {
        "code": "mintkey:invalid_target",
        "title": "Invalid grantee",
        "reason": "agent_not_active",
    }
    assert _binds_tenant(revoked_session)


# ---------------------------------------------------------------------------
# C-5af03f26 — the view
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-5af03f26")
def test_C_5af03f26_grant_view_maps_a_record_and_a_list_row() -> None:
    past = NOW - timedelta(hours=1)
    record_wire_id = db_uuid_to_wire(PERM_ID, "perm")
    record = GrantRecord(
        id=str(PERM_ID),
        wire_id=record_wire_id,
        agent_id=str(TARGET_ID),
        service_id=str(SERVICE_ID),
        action="call",
        constraints=CONSTRAINTS,
        expires_at=past,
        grantor_type="agent",
        grantor_id=str(AGENT_ID),
        created_at=NOW - timedelta(days=2),
        created=True,
    )

    view = grant_view(record, NOW)

    assert set(view) == VIEW_KEYS
    assert view["id"] == record_wire_id
    assert view["service_id"] == db_uuid_to_wire(SERVICE_ID, "svc")
    assert view["agent_id"] == db_uuid_to_wire(TARGET_ID, "agent")
    assert view["action"] == "call"
    assert view["constraints"] == CONSTRAINTS
    assert view["expires_at"] == past.isoformat()
    assert view["expired"] is True
    assert view["grantor_type"] == "agent"
    assert view["grantor_id"] == db_uuid_to_wire(AGENT_ID, "agent")
    assert view["created_at"] == (NOW - timedelta(days=2)).isoformat()

    row = SimpleNamespace(
        id=str(PERM_ID),
        agent_id=str(TARGET_ID),
        service_id=str(SERVICE_ID),
        action="read",
        constraints=json.dumps(CONSTRAINTS),
        expires_at=None,
        grantor_type="operator",
        grantor_id=None,
        created_at=None,
    )

    list_view = grant_view(row, NOW)

    assert set(list_view) == VIEW_KEYS
    assert list_view["id"] == db_uuid_to_wire(PERM_ID, "perm")
    assert list_view["id"].startswith("perm_")
    assert list_view["service_id"] == db_uuid_to_wire(SERVICE_ID, "svc")
    assert list_view["agent_id"] == db_uuid_to_wire(TARGET_ID, "agent")
    assert list_view["constraints"] == CONSTRAINTS
    assert isinstance(list_view["constraints"], dict)
    assert list_view["expires_at"] is None
    assert list_view["expired"] is False
    assert list_view["created_at"] is None
