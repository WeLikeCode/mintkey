"""Unit tests (red, second pass): decide, cancel, list and get of task 3.2.

The earlier red pass left ``tests/unit/admin_api/test_access_requests_decide.py``
in place. This file adds the new tests of this pass beside it and shares
nothing with it, so the earlier tests, fixtures and helpers stay untouched.

The grant-writer fake here counts only the grants it actually wrote (the
answer to Q-006): a ``write_grant`` call that raises before returning has
written no grant row, so a blocked approval counts zero grants.

Covered scenarios of ``agent-access-requests``:

  - "A requester cancels its own pending request" — both scenarios: the
    ``FOR UPDATE`` SELECT pins the tenant and the requester, the UPDATE
    carries ``AND status = 'pending'`` and sets the cancelled row, one
    ``access_request.cancelled`` event is written, both wire forms of the id
    work, the refusals write nothing, and a cancel whose UPDATE returns no
    row is the 409 ``request_not_pending`` refusal with ``status`` null;
  - "The owner or an operator decides a request" — all eight scenarios: the
    ttl arithmetic and the decision-ttl check, the owner approval, the
    operator approval with the cap and the null decider, the denial, who may
    decide and when, the blocked approvals, the failing dependency that
    leaves no half decision, and the overdue request that cannot be decided;
  - "Requests are listed by their audience" — both scenarios: ``get`` and
    the list filters that bind in the statement;
  - "Pending requests end after 72 hours" › every function sweeps first: the
    first statement of create, cancel, decide, list and get contains
    ``status = 'expired'``.

The fake session answers the sweep UPDATE, the request, agent and list
SELECTs and the decision UPDATE by substring; the audit chokepoint and
``write_grant`` are patched so the tests read the events and the grant calls
without a real audit chain or grant table.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md`
    — Pending requests end after 72 hours; A requester cancels its own
    pending request; The owner or an operator decides a request; Requests
    are listed by their audience
  - `openspec/changes/agent-access-requests/design.md` — D1, D3, D4, D5
  - Q-006 — the fake grant writer counts only grants it wrote
"""

from __future__ import annotations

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

from admin_api.services import access_requests  # noqa: E402
from admin_api.services.access_requests import (  # noqa: E402
    AccessRequestError,
    approved_ttl_seconds,
    cancel_access_request,
    check_decision_ttl,
    create_access_request,
    decide_access_request,
    get_access_request,
    list_access_requests,
)
from admin_api.services.grant_expiry import (  # noqa: E402
    GrantExpiryError,
)
from admin_api.services.grants import (  # noqa: E402
    GrantConflict,
    Grantor,
    GrantRecord,
    grant_granted_audit_payload,
)
from admin_api.utils.wire_ids import db_uuid_to_wire  # noqa: E402

TENANT = UUID("00000000-0000-0000-0000-000000000001")
REQUESTER = UUID("00000000-0000-0000-0000-0000000000a1")
OWNER = UUID("00000000-0000-0000-0000-0000000000a2")
OTHER_AGENT = UUID("00000000-0000-0000-0000-0000000000a4")
SERVICE = UUID("00000000-0000-0000-0000-0000000000ab")
REQUEST = UUID("00000000-0000-0000-0000-0000000000b1")
REQUEST2 = UUID("00000000-0000-0000-0000-0000000000b5")
UNKNOWN = UUID("00000000-0000-0000-0000-0000000000b9")
PERM = UUID("00000000-0000-0000-0000-0000000000c1")
OPERATOR = UUID("00000000-0000-0000-0000-0000000000c2")

NOW = datetime(2026, 12, 3, 15, 0, tzinfo=timezone.utc)

REQ_WIRE = db_uuid_to_wire(REQUEST, "areq")
REQ2_WIRE = db_uuid_to_wire(REQUEST2, "areq")
REQ2_HEX = "areq_" + REQUEST2.hex
UNKNOWN_WIRE = db_uuid_to_wire(UNKNOWN, "areq")
SVC_WIRE = db_uuid_to_wire(SERVICE, "svc")
REQUESTER_WIRE = db_uuid_to_wire(REQUESTER, "agent")
OWNER_WIRE = db_uuid_to_wire(OWNER, "agent")
PERM_WIRE = db_uuid_to_wire(PERM, "perm")


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class _Slice:
    """The slice of a SQLAlchemy result the rules use."""

    def __init__(self, rows: list[Any] | None = None) -> None:
        self._rows = list(rows or [])

    def fetchone(self) -> Any | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[Any]:
        return list(self._rows)


class _EventLog:
    """The audit events the rules wrote."""

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []


def _patch_audit(
    monkeypatch: pytest.MonkeyPatch,
    log: _EventLog,
    fail_on: str | None = None,
) -> None:
    async def fake_audit(
        session: Any,
        tenant_id: Any,
        event_type: str,
        actor_id: Any,
        actor_type: str,
        target_id: Any,
        target_type: str | None,
        payload: dict[str, Any],
    ) -> None:
        if fail_on is not None and event_type == fail_on:
            raise RuntimeError(f"audit exploded: {event_type}")
        log.events.append(
            {
                "tenant_id": tenant_id,
                "event_type": event_type,
                "actor_id": actor_id,
                "actor_type": actor_type,
                "target_id": target_id,
                "target_type": target_type,
                "payload": payload,
            }
        )

    monkeypatch.setattr(access_requests, "audit_emit", fake_audit, raising=False)


def _patch_grant_writer(
    monkeypatch: pytest.MonkeyPatch,
    calls: list[dict[str, Any]],
    record: GrantRecord | None = None,
    exc: BaseException | None = None,
) -> None:
    """Patch ``write_grant``; ``calls`` counts only grants that were written.

    A call that raises (``exc``) appends nothing — the answer to Q-006.
    """

    async def fake_write_grant(
        session: Any,
        *,
        tenant_id: Any,
        agent_id: Any,
        service_id: Any,
        action: Any,
        constraints: Any,
        expires_at: Any,
        grantor: Any,
        now: Any = None,
    ) -> GrantRecord:
        if exc is not None:
            raise exc
        calls.append(
            {
                "tenant_id": tenant_id,
                "agent_id": agent_id,
                "service_id": service_id,
                "action": action,
                "constraints": constraints,
                "expires_at": expires_at,
                "grantor": grantor,
                "now": now,
            }
        )
        assert record is not None, "the test must give a record to return"
        return record

    monkeypatch.setattr(
        access_requests, "write_grant", fake_write_grant, raising=False
    )


def _grant_row(**overrides: Any) -> GrantRecord:
    fields: dict[str, Any] = {
        "id": str(PERM),
        "wire_id": PERM_WIRE,
        "agent_id": str(REQUESTER),
        "service_id": str(SERVICE),
        "action": "call",
        "constraints": {},
        "expires_at": NOW + timedelta(seconds=1800),
        "grantor_type": "agent",
        "grantor_id": str(OWNER),
        "created_at": NOW,
        "created": True,
    }
    fields.update(overrides)
    return GrantRecord(**fields)


def _stub_row(**overrides: Any) -> Any:
    fields: dict[str, Any] = {
        "id": REQUEST,
        "tenant_id": TENANT,
        "service_id": SERVICE,
        "service_slug": "payments",
        "service_name": "Payments",
        "requester_agent_id": REQUESTER,
        "requester_agent_name": "Requester",
        "owner_agent_id": OWNER,
        "actions": ["call"],
        "reason": "need to charge",
        "requested_ttl_seconds": 3600,
        "status": "pending",
        "decided_by_type": None,
        "decided_by_id": None,
        "decided_at": None,
        "decision_note": None,
        "grant_id": None,
        "created_at": NOW - timedelta(hours=1),
        "pending_until": NOW + timedelta(hours=71),
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


def _pick(params: dict[str, Any], name: str) -> Any | None:
    return params.get(name)


def _eq(left: Any, right: Any) -> bool:
    return str(left) == str(right)


def _carries(params: dict[str, Any], value: Any) -> bool:
    """True when any bound parameter carries ``value``."""
    return any(_eq(bound, value) for bound in params.values())


def _as_dict(result: Any) -> dict[str, Any]:
    """The result as a dict, empty when the call answered nothing useful."""
    return result if isinstance(result, dict) else {}


class _FakeSession:
    """A fake session over the sweep, request, agent, list and UPDATE."""

    def __init__(
        self,
        *,
        request_row: Any | None = None,
        agent_row: Any | None = None,
        sweep_rows: list[Any] | None = None,
        update_rows: list[Any] | None = None,
        select_rows: list[Any] | None = None,
    ) -> None:
        self.request_row = request_row
        self.agent_row = agent_row
        self.sweep_rows = list(sweep_rows or [])
        self.update_rows = update_rows
        self.select_rows = list(select_rows or [])
        self.statements: list[tuple[str, dict[str, Any]]] = []
        self.updates: list[tuple[str, dict[str, Any]]] = []
        self.commit_calls = 0
        self.rollback_calls = 0

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Slice:
        sql = " ".join(str(statement).split())
        bound = dict(params or {})
        self.statements.append((sql, bound))
        lowered = sql.lower()

        if lowered.startswith("update") and "service_access_requests" in lowered:
            if "status = 'expired'" in lowered:
                return _Slice(self.sweep_rows)
            self.updates.append((sql, bound))
            if self.update_rows is None:
                return _Slice([self._fresh_row(bound)])
            return _Slice(list(self.update_rows))

        if "for update" in lowered and "service_access_requests" in lowered:
            return _Slice(
                [] if self.request_row is None else [self.request_row]
            )

        if " from agents" in lowered:
            return _Slice([] if self.agent_row is None else [self.agent_row])

        return _Slice(self.select_rows)

    def _fresh_row(self, params: dict[str, Any]) -> Any:
        base = self.request_row
        return SimpleNamespace(
            id=getattr(base, "id", REQUEST),
            tenant_id=getattr(base, "tenant_id", TENANT),
            service_id=getattr(base, "service_id", SERVICE),
            service_slug=getattr(base, "service_slug", "payments"),
            service_name=getattr(base, "service_name", "Payments"),
            requester_agent_id=getattr(base, "requester_agent_id", REQUESTER),
            requester_agent_name=getattr(
                base, "requester_agent_name", "Requester"
            ),
            actions=getattr(base, "actions", ["call"]),
            reason=getattr(base, "reason", "need to charge"),
            requested_ttl_seconds=getattr(
                base, "requested_ttl_seconds", 3600
            ),
            status=_pick(params, "status") or "pending",
            decided_by_type=_pick(params, "decided_by_type"),
            decided_by_id=_pick(params, "decided_by_id"),
            decided_at=_pick(params, "decided_at"),
            decision_note=_pick(params, "decision_note"),
            grant_id=_pick(params, "grant_id"),
            created_at=getattr(base, "created_at", NOW),
            pending_until=getattr(
                base, "pending_until", NOW + timedelta(hours=71)
            ),
        )

    async def commit(self) -> None:
        self.commit_calls += 1

    async def rollback(self) -> None:
        self.rollback_calls += 1


async def _ask_decide(
    session: _FakeSession,
    *,
    decision: str = "approve",
    decider: Grantor,
    ttl_seconds: int | None = None,
    note: str | None = None,
    request_id: str = REQ_WIRE,
) -> Any:
    return await decide_access_request(
        session,
        tenant_id=TENANT,
        request_id=request_id,
        decision=decision,
        decider=decider,
        ttl_seconds=ttl_seconds,
        note=note,
        now=NOW,
    )


async def _catch(exc_type: type[BaseException], coro: Any) -> Any:
    with pytest.raises(exc_type) as caught:
        await coro
    return caught.value


def _has_limit_200(lowered: str, bound: dict[str, Any]) -> bool:
    if " limit 200" in lowered:
        return True
    if " limit " in lowered:
        return _carries(bound, 200)
    return False


def _assert_list_shape(sql: str, bound: dict[str, Any]) -> None:
    lowered = sql.lower()
    assert lowered.startswith("select"), f"a list must SELECT, got: {sql}"
    assert "tenant_id" in lowered, f"a list must pin the tenant: {sql}"
    assert _carries(bound, TENANT), f"a list must bind the tenant: {bound}"
    assert "order by" in lowered and "created_at" in lowered, (
        f"a list must order by created_at: {sql}"
    )
    assert _has_limit_200(lowered, bound), f"a list must limit 200: {sql}"


def _only_list_select(
    session: _FakeSession,
) -> tuple[str, dict[str, Any]]:
    selects = [
        (sql, bound)
        for sql, bound in session.statements
        if sql.lower().startswith("select")
        and "for update" not in sql.lower()
        and " from agents" not in sql.lower()
    ]
    assert len(selects) == 1, (
        f"a list must issue exactly one SELECT, got: {session.statements}"
    )
    return selects[0]


def _first_is_sweep(session: _FakeSession, name: str) -> None:
    assert session.statements, f"{name} must issue at least the sweep"
    first_sql = session.statements[0][0].lower()
    assert "status = 'expired'" in first_sql, (
        f"{name} must sweep first, its first statement is: {first_sql}"
    )


# ---------------------------------------------------------------------------
# C-4c7bb8be — ttl arithmetic and the decision ttl check
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-4c7bb8be")
def test_C_4c7bb8be_ttl_bounds_and_decision_ttl_types() -> None:
    assert approved_ttl_seconds(3600, None, 604800) == 3600
    assert approved_ttl_seconds(3600, 600, 604800) == 600
    assert approved_ttl_seconds(3600, 7200, 604800) == 3600
    assert approved_ttl_seconds(7776000, None, 604800) == 604800

    assert check_decision_ttl(None) is None
    assert check_decision_ttl(60) == 60
    assert check_decision_ttl(7776000) == 7776000

    for value, reason in (
        (59, "ttl_out_of_range"),
        (7776001, "ttl_out_of_range"),
        ("600", "ttl_not_integer"),
        (600.0, "ttl_not_integer"),
        (True, "ttl_not_integer"),
    ):
        with pytest.raises(AccessRequestError) as caught:
            check_decision_ttl(value)
        error = caught.value
        assert error.status_code == 422, f"{value!r} must refuse with 422"
        assert error.code == "invalid_ttl"
        assert error.title == "Invalid ttl_seconds"
        assert error.detail.get("reason") == reason, f"for {value!r}"


# ---------------------------------------------------------------------------
# C-e402a87e — the owner approves
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-e402a87e")
@pytest.mark.asyncio
async def test_C_e402a87e_owner_approval_grants_and_audits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("MINTKEY_AGENT_GRANT_MAX_TTL", raising=False)
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_row()
    _patch_grant_writer(monkeypatch, grant_calls, record)
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )

    result = await _ask_decide(
        session,
        decision="approve",
        decider=Grantor("agent", str(OWNER)),
        ttl_seconds=1800,
    )

    assert len(grant_calls) == 1, "the approval must write one grant"
    call = grant_calls[0]
    assert _eq(call["tenant_id"], TENANT)
    assert _eq(call["agent_id"], REQUESTER), "the requester is the grantee"
    assert _eq(call["service_id"], SERVICE)
    assert call["action"] == "call"
    assert call["constraints"] == {}
    assert call["expires_at"] == NOW + timedelta(seconds=1800)
    assert call["grantor"] == Grantor("agent", str(OWNER))
    assert call["now"] == NOW

    assert len(session.updates) == 1, "the approval must update the row once"
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _eq(_pick(bound, "status"), "approved")
    assert _eq(_pick(bound, "decided_by_type"), "agent")
    assert _eq(_pick(bound, "decided_by_id"), OWNER)
    assert _pick(bound, "decided_at") == NOW
    assert _eq(_pick(bound, "grant_id"), PERM)

    types = [event["event_type"] for event in log.events]
    assert "agent.permission.granted" in types
    assert "access_request.approved" in types
    granted = next(
        event
        for event in log.events
        if event["event_type"] == "agent.permission.granted"
    )
    approved = next(
        event
        for event in log.events
        if event["event_type"] == "access_request.approved"
    )
    for event in (granted, approved):
        assert _eq(event["actor_id"], OWNER)
        assert event["actor_type"] == "agent"
    assert granted["payload"] == grant_granted_audit_payload(record)
    assert approved["payload"].get("request_id") == REQ_WIRE

    view = _as_dict(result)
    assert view.get("status") == "approved"
    assert view.get("id") == REQ_WIRE
    assert view.get("decided_by_id") == OWNER_WIRE
    grant = view.get("grant") or {}
    assert grant.get("id") == PERM_WIRE
    assert grant.get("action") == "call"
    assert grant.get("expires_at") == (
        NOW + timedelta(seconds=1800)
    ).isoformat()


# ---------------------------------------------------------------------------
# C-55d41a4c — an operator approves and the cap applies
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-55d41a4c")
@pytest.mark.asyncio
async def test_C_55d41a4c_operator_approval_cap_and_anonymous_decider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MINTKEY_AGENT_GRANT_MAX_TTL", "3600")
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_row(grantor_type="operator", grantor_id=str(OPERATOR))
    _patch_grant_writer(monkeypatch, grant_calls, record)
    session = _FakeSession(
        request_row=_stub_row(
            owner_agent_id=None, requested_ttl_seconds=7_776_000
        ),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )

    result = await _ask_decide(
        session,
        decision="approve",
        decider=Grantor("operator", str(OPERATOR)),
    )

    assert len(grant_calls) == 1, "the approval must write one grant"
    call = grant_calls[0]
    assert call["grantor"] == Grantor("operator", str(OPERATOR))
    assert call["expires_at"] == NOW + timedelta(seconds=3600), (
        "the cap must clamp the 7776000-second request"
    )
    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert _eq(_pick(bound, "status"), "approved")
    assert _eq(_pick(bound, "decided_by_type"), "operator")
    assert _eq(_pick(bound, "decided_by_id"), OPERATOR)

    assert len(log.events) == 2
    for event in log.events:
        assert _eq(event["actor_id"], OPERATOR)
        assert event["actor_type"] == "operator"

    view = _as_dict(result)
    assert view.get("status") == "approved"
    grant = view.get("grant") or {}
    assert grant.get("expires_at") == (NOW + timedelta(seconds=3600)).isoformat()

    # Again, as an operator with no identity: the decider and actor are null,
    # and no self_decision is raised for an operator.
    second_log = _EventLog()
    _patch_audit(monkeypatch, second_log)
    second_calls: list[dict[str, Any]] = []
    second_record = _grant_row(grantor_type="operator", grantor_id=None)
    _patch_grant_writer(monkeypatch, second_calls, second_record)
    second_session = _FakeSession(
        request_row=_stub_row(
            owner_agent_id=None, requested_ttl_seconds=7_776_000
        ),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )

    second_result = await _ask_decide(
        second_session,
        decision="approve",
        decider=Grantor("operator", None),
    )

    assert len(second_calls) == 1
    assert second_calls[0]["grantor"] == Grantor("operator", None)
    assert len(second_session.updates) == 1
    second_view = _as_dict(second_result)
    assert second_view.get("status") == "approved"
    assert second_view.get("decided_by_id") is None, (
        "an operator without an id decides anonymously"
    )
    assert len(second_log.events) == 2
    for event in second_log.events:
        assert event["actor_id"] is None
        assert event["actor_type"] == "operator"


# ---------------------------------------------------------------------------
# C-8601f2a5 — a denial
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-8601f2a5")
@pytest.mark.asyncio
async def test_C_8601f2a5_denial_records_note_without_grant(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    session = _FakeSession(request_row=_stub_row())

    result = await _ask_decide(
        session,
        decision="deny",
        decider=Grantor("agent", str(OWNER)),
        note="not now",
    )

    assert grant_calls == [], "a denial must not write a grant"
    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _eq(_pick(bound, "status"), "denied")
    assert _eq(_pick(bound, "decided_by_type"), "agent")
    assert _eq(_pick(bound, "decided_by_id"), OWNER)
    assert _pick(bound, "decided_at") == NOW
    assert _pick(bound, "decision_note") == "not now"

    assert len(log.events) == 1
    event = log.events[0]
    assert event["event_type"] == "access_request.denied"
    assert _eq(event["actor_id"], OWNER)
    assert event["actor_type"] == "agent"

    view = _as_dict(result)
    assert view.get("status") == "denied"
    assert view.get("decision_note") == "not now"
    assert "grant" not in view, "a denial has no grant"


# ---------------------------------------------------------------------------
# C-36a05aee — who may decide, and when
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-36a05aee")
@pytest.mark.asyncio
async def test_C_36a05aee_decider_authority_and_refusals(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    refusal_log = _EventLog()
    _patch_audit(monkeypatch, refusal_log)
    refusal_calls: list[dict[str, Any]] = []
    _patch_grant_writer(monkeypatch, refusal_calls, _grant_row())

    # An agent that does not own the service may not decide.
    session = _FakeSession(request_row=_stub_row(owner_agent_id=OTHER_AGENT))
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 403
    assert error.code == "not_owner"
    assert not session.updates

    # An agent may not decide on an operator-owned service either.
    session = _FakeSession(request_row=_stub_row(owner_agent_id=None))
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 403
    assert error.code == "not_owner"
    assert not session.updates

    # The owner may not decide a request it made itself.
    session = _FakeSession(request_row=_stub_row(requester_agent_id=OWNER))
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 403
    assert error.code == "self_decision"
    assert not session.updates

    # A request that is not pending cannot be decided.
    session = _FakeSession(request_row=_stub_row(status="denied"))
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "denied"
    assert not session.updates

    # An unknown id is not found.
    session = _FakeSession(request_row=None)
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert not session.updates

    assert refusal_calls == [], "no refusal may write a grant"
    assert refusal_log.events == [], "no refusal may write an event"

    # An operator decides on an agent-owned service: success.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_row(grantor_type="operator", grantor_id=str(OPERATOR))
    _patch_grant_writer(monkeypatch, grant_calls, record)
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )

    result = await _ask_decide(
        session,
        decision="approve",
        decider=Grantor("operator", str(OPERATOR)),
    )

    view = _as_dict(result)
    assert view.get("status") == "approved", (
        "an operator may decide on an agent-owned service"
    )
    assert len(grant_calls) == 1
    assert len(session.updates) == 1


# ---------------------------------------------------------------------------
# C-12d05c45 — approval blocked
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-12d05c45")
@pytest.mark.asyncio
async def test_C_12d05c45_blocked_approvals_write_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked_updates = 0
    blocked_events = 0
    blocked_grants = 0

    # The requester's agent row is revoked.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="revoked"),
    )
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 409
    assert error.code == "requester_not_active"
    blocked_updates += len(session.updates)
    blocked_events += len(log.events)
    blocked_grants += len(grant_calls)

    # write_grant raises GrantConflict: no grant row was written.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls = []
    _patch_grant_writer(
        monkeypatch, grant_calls, None, exc=GrantConflict("conflict")
    )
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 409
    assert error.code == "grant_conflict"
    blocked_updates += len(session.updates)
    blocked_events += len(log.events)
    blocked_grants += len(grant_calls)

    # write_grant raises GrantExpiryError with its reason.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls = []
    _patch_grant_writer(
        monkeypatch,
        grant_calls,
        None,
        exc=GrantExpiryError("expires_at_in_past"),
    )
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 422
    assert error.code == "invalid_expires_at"
    assert error.detail.get("reason") == "expires_at_in_past"
    blocked_updates += len(session.updates)
    blocked_events += len(log.events)
    blocked_grants += len(grant_calls)

    assert blocked_updates == 0, "a blocked approval must not update the row"
    assert blocked_events == 0, "a blocked approval must write no event"
    assert blocked_grants == 0, "a blocked approval must write no grant"


# ---------------------------------------------------------------------------
# C-34767b7a — a failing dependency does not leave half a decision
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-34767b7a")
@pytest.mark.asyncio
async def test_C_34767b7a_failed_dependency_leaves_no_half_decision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_updates: list[str] = []
    commits = 0
    rollbacks = 0

    # audit_emit raises for access_request.approved after write_grant returned.
    log = _EventLog()
    _patch_audit(monkeypatch, log, fail_on="access_request.approved")
    grant_calls: list[dict[str, Any]] = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )
    with pytest.raises(RuntimeError):
        await _ask_decide(session, decider=Grantor("agent", str(OWNER)))
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound in session.updates)

    # The request is denied: a decision on it is refused.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    session = _FakeSession(request_row=_stub_row(status="denied"))
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "denied"
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound in session.updates)

    # The UPDATE of an approval returns no row: the decision lost the race.
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
        update_rows=[],
    )
    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") is None, "a lost race has no status"
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound in session.updates)

    assert commits == 0, "the rules must never commit themselves"
    assert rollbacks == 0, "the rules must never roll back themselves"
    assert seen_updates, "the approval UPDATE must have run"
    for sql in seen_updates:
        assert "status = 'pending'" in sql.lower(), sql


# ---------------------------------------------------------------------------
# C-e68e1b8e — an overdue request cannot be decided
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-e68e1b8e")
@pytest.mark.asyncio
async def test_C_e68e1b8e_expired_request_refuses_decision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    expired_row = _stub_row(status="expired")
    session = _FakeSession(
        request_row=expired_row,
        sweep_rows=[expired_row],
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )

    error = await _catch(
        AccessRequestError,
        _ask_decide(session, decider=Grantor("agent", str(OWNER))),
    )

    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "expired"
    assert session.updates == [], "an expired request must not be decided"


# ---------------------------------------------------------------------------
# C-25c3364a — cancel, and what cannot be cancelled
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-25c3364a")
@pytest.mark.asyncio
async def test_C_25c3364a_cancel_flow_refuses_and_writes_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    session = _FakeSession(request_row=_stub_row())

    result = await cancel_access_request(
        session,
        tenant_id=TENANT,
        requester_agent_id=str(REQUESTER),
        request_id=REQ_WIRE,
        now=NOW,
    )

    selects = [
        (sql, bound)
        for sql, bound in session.statements
        if "for update" in sql.lower()
    ]
    assert len(selects) == 1, "the cancel must select the request once"
    select_sql, select_bound = selects[0]
    assert "for update" in select_sql.lower(), select_sql
    assert _carries(select_bound, TENANT), "the SELECT must bind the tenant"
    assert _carries(select_bound, REQUESTER), (
        "the SELECT must bind the requester"
    )

    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _eq(_pick(bound, "status"), "cancelled")
    assert _eq(_pick(bound, "decided_by_type"), "agent")
    assert _eq(_pick(bound, "decided_by_id"), REQUESTER)
    assert _pick(bound, "decided_at") == NOW

    assert len(log.events) == 1
    event = log.events[0]
    assert event["event_type"] == "access_request.cancelled"
    assert _eq(event["actor_id"], REQUESTER)
    assert event["actor_type"] == "agent"
    payload = event["payload"]
    assert payload.get("request_id") == REQ_WIRE
    assert payload.get("service_id") == SVC_WIRE
    assert payload.get("requester_agent_id") == REQUESTER_WIRE
    assert payload.get("action") == "call"

    view = _as_dict(result)
    assert view.get("status") == "cancelled"
    assert view.get("id") == REQ_WIRE

    # Again, for another pending request in the 32-hex form decode_wire_id
    # also accepts.
    second_log = _EventLog()
    _patch_audit(monkeypatch, second_log)
    second_session = _FakeSession(request_row=_stub_row(id=REQUEST2))
    second_result = await cancel_access_request(
        second_session,
        tenant_id=TENANT,
        requester_agent_id=str(REQUESTER),
        request_id=REQ2_HEX,
        now=NOW,
    )
    assert len(second_session.updates) == 1
    second_select_bound = [
        bound_params
        for sql, bound_params in second_session.statements
        if "for update" in sql.lower()
    ][0]
    assert _carries(second_select_bound, REQUEST2), (
        "the 32-hex form must resolve to the same request"
    )
    second_view = _as_dict(second_result)
    assert second_view.get("status") == "cancelled"
    assert second_view.get("id") == REQ2_WIRE
    assert len(second_log.events) == 1

    # Now the refusals: no UPDATE and no event for any of them.
    refusal_log = _EventLog()
    _patch_audit(monkeypatch, refusal_log)

    # Another agent's request is not the caller's: not found.
    other_session = _FakeSession(request_row=None)
    error = await _catch(
        AccessRequestError,
        cancel_access_request(
            other_session,
            tenant_id=TENANT,
            requester_agent_id=str(OTHER_AGENT),
            request_id=REQ_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert other_session.updates == []

    # The request was approved before the cancel: not pending.
    approved_session = _FakeSession(request_row=_stub_row(status="approved"))
    error = await _catch(
        AccessRequestError,
        cancel_access_request(
            approved_session,
            tenant_id=TENANT,
            requester_agent_id=str(REQUESTER),
            request_id=REQ_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "approved"
    assert approved_session.updates == []

    # An unknown id is not found.
    unknown_session = _FakeSession(request_row=None)
    error = await _catch(
        AccessRequestError,
        cancel_access_request(
            unknown_session,
            tenant_id=TENANT,
            requester_agent_id=str(REQUESTER),
            request_id=UNKNOWN_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert unknown_session.updates == []

    assert refusal_log.events == [], "a refusal must write no event"


# ---------------------------------------------------------------------------
# C-1a1c0993 — a cancel that loses the race
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-1a1c0993")
@pytest.mark.asyncio
async def test_C_1a1c0993_cancel_racing_update_answers_not_pending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    session = _FakeSession(request_row=_stub_row(), update_rows=[])

    error = await _catch(
        AccessRequestError,
        cancel_access_request(
            session,
            tenant_id=TENANT,
            requester_agent_id=str(REQUESTER),
            request_id=REQ_WIRE,
            now=NOW,
        ),
    )

    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") is None, "a lost race has no status"
    assert len(session.updates) == 1, "the UPDATE must have run"
    assert log.events == [], "a lost race must write no event"


# ---------------------------------------------------------------------------
# C-8177bc0b — get
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-8177bc0b")
@pytest.mark.asyncio
async def test_C_8177bc0b_get_view_or_not_found(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session = _FakeSession(request_row=_stub_row())

    result = await get_access_request(
        session,
        tenant_id=TENANT,
        request_id=REQ_WIRE,
        now=NOW,
    )

    view = _as_dict(result)
    assert view.get("id") == REQ_WIRE, (
        "a stored request must come back as its view"
    )
    assert view.get("status") == "pending"
    assert view.get("service_slug") == "payments"

    # The routes pass the decoded id: the dashed form resolves too.
    dashed_session = _FakeSession(request_row=_stub_row(id=REQUEST2))
    dashed_result = await get_access_request(
        dashed_session,
        tenant_id=TENANT,
        request_id=str(REQUEST2),
        now=NOW,
    )
    dashed_view = _as_dict(dashed_result)
    assert dashed_view.get("id") == REQ2_WIRE

    unknown_session = _FakeSession(request_row=None)
    error = await _catch(
        AccessRequestError,
        get_access_request(
            unknown_session,
            tenant_id=TENANT,
            request_id=str(UNKNOWN),
            now=NOW,
        ),
    )
    assert error.status_code == 404
    assert error.code == "not_found"


# ---------------------------------------------------------------------------
# C-b8bff753 — filters reach the statement
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-b8bff753")
@pytest.mark.asyncio
async def test_C_b8bff753_list_filters_bind_in_sql(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # No filter: the tenant's requests, newest first.
    session = _FakeSession(select_rows=[_stub_row()])
    result = await list_access_requests(session, tenant_id=TENANT, now=NOW)
    views = result if isinstance(result, list) else []
    assert len(views) == 1, "the list must return the stored row's view"
    assert _as_dict(views[0]).get("id") == REQ_WIRE
    sql, bound = _only_list_select(session)
    _assert_list_shape(sql, bound)

    # The requester filter binds the given id.
    session = _FakeSession(select_rows=[_stub_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT,
        now=NOW,
        requester_agent_id=str(REQUESTER),
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _only_list_select(session)
    _assert_list_shape(sql, bound)
    assert _carries(bound, REQUESTER), f"the filter must bind: {bound}"

    # The owner filter and the status filter bind together.
    session = _FakeSession(select_rows=[_stub_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT,
        now=NOW,
        owner_agent_id=str(OWNER),
        status="pending",
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _only_list_select(session)
    _assert_list_shape(sql, bound)
    assert _carries(bound, OWNER), f"the filter must bind: {bound}"
    assert _carries(bound, "pending"), f"the status must bind: {bound}"

    # A slug service filter binds the slug; the fake answers no row.
    session = _FakeSession(select_rows=[])
    result = await list_access_requests(
        session,
        tenant_id=TENANT,
        now=NOW,
        service_ref="payments",
    )
    views = result if isinstance(result, list) else []
    assert views == [], "an unknown slug gives an empty list"
    sql, bound = _only_list_select(session)
    _assert_list_shape(sql, bound)
    assert _carries(bound, "payments"), f"the slug must bind: {bound}"

    # A decodable svc_ id binds the decoded service id.
    session = _FakeSession(select_rows=[_stub_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT,
        now=NOW,
        service_ref=SVC_WIRE,
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _only_list_select(session)
    _assert_list_shape(sql, bound)
    assert _carries(bound, SERVICE), (
        f"the decoded service id must bind: {bound}"
    )

    # A svc_ value that does not decode: 422 invalid_id, after the sweep and
    # before any other statement.
    session = _FakeSession(select_rows=[])
    error = await _catch(
        AccessRequestError,
        list_access_requests(
            session,
            tenant_id=TENANT,
            now=NOW,
            service_ref="svc_xyz",
        ),
    )
    assert error.status_code == 422
    assert error.code == "invalid_id"
    assert error.detail.get("field") == "service_id"
    assert len(session.statements) == 1, (
        f"no statement may follow the sweep: {session.statements}"
    )
    assert "status = 'expired'" in session.statements[0][0].lower()


# ---------------------------------------------------------------------------
# C-cac43438 — every function sweeps first
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-cac43438")
@pytest.mark.asyncio
async def test_C_cac43438_all_rules_sweep_overdue_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _EventLog()
    _patch_audit(monkeypatch, log)
    grant_calls: list[dict[str, Any]] = []
    _patch_grant_writer(monkeypatch, grant_calls, _grant_row())
    monkeypatch.delenv("MINTKEY_AGENT_GRANT_MAX_TTL", raising=False)

    create_session = _FakeSession()
    with pytest.raises(AccessRequestError):
        await create_access_request(
            create_session,
            tenant_id=TENANT,
            requester_agent_id=str(REQUESTER),
            service_ref="payments",
            action="call",
            ttl_seconds=3600,
            reason=None,
            now=NOW,
        )
    _first_is_sweep(create_session, "create_access_request")

    cancel_session = _FakeSession(request_row=_stub_row())
    await cancel_access_request(
        cancel_session,
        tenant_id=TENANT,
        requester_agent_id=str(REQUESTER),
        request_id=REQ_WIRE,
        now=NOW,
    )
    _first_is_sweep(cancel_session, "cancel_access_request")

    decide_session = _FakeSession(
        request_row=_stub_row(),
        agent_row=SimpleNamespace(id=REQUESTER, status="active"),
    )
    await _ask_decide(decide_session, decider=Grantor("agent", str(OWNER)))
    _first_is_sweep(decide_session, "decide_access_request")

    list_session = _FakeSession(select_rows=[])
    await list_access_requests(list_session, tenant_id=TENANT, now=NOW)
    _first_is_sweep(list_session, "list_access_requests")

    get_session = _FakeSession(request_row=_stub_row())
    await get_access_request(
        get_session,
        tenant_id=TENANT,
        request_id=REQ_WIRE,
        now=NOW,
    )
    _first_is_sweep(get_session, "get_access_request")
