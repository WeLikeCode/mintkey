"""Unit tests: the access-request rules of task 3.2.

Covered scenarios of ``agent-access-requests``:

  - "A requester cancels its own pending request" › cancel, and what cannot
    be cancelled: the ``FOR UPDATE`` SELECT pins the tenant and the requester,
    the UPDATE carries ``AND status = 'pending'`` and sets the cancelled row,
    one ``access_request.cancelled`` event is written, both wire forms of the
    id work, and the refusals write nothing;
  - › a cancel that loses the race: the UPDATE returning no row is the 409
    ``request_not_pending`` refusal with ``status`` null and no event;
  - "The owner or an operator decides a request" — all eight scenarios: the
    ttl arithmetic and the decision-ttl check, the owner approval, the
    operator approval with the cap and the null decider, the denial, who may
    decide and when, the blocked approvals, the failing dependency that
    leaves no half decision, and the overdue request that cannot be decided;
  - "Requests are listed by their audience" › get and › filters reach the
    statement;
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

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
REQUESTER_ID = UUID("00000000-0000-0000-0000-0000000000a1")
OWNER_ID = UUID("00000000-0000-0000-0000-0000000000a2")
OTHER_AGENT_ID = UUID("00000000-0000-0000-0000-0000000000a4")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")
REQUEST_ID = UUID("00000000-0000-0000-0000-0000000000b1")
REQUEST2_ID = UUID("00000000-0000-0000-0000-0000000000b5")
UNKNOWN_ID = UUID("00000000-0000-0000-0000-0000000000b9")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000c1")
OPERATOR_ID = UUID("00000000-0000-0000-0000-0000000000c2")

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)

REQUEST_WIRE = db_uuid_to_wire(REQUEST_ID, "areq")
REQUEST2_WIRE = db_uuid_to_wire(REQUEST2_ID, "areq")
REQUEST2_HEX = "areq_" + REQUEST2_ID.hex
UNKNOWN_WIRE = db_uuid_to_wire(UNKNOWN_ID, "areq")
SERVICE_WIRE = db_uuid_to_wire(SERVICE_ID, "svc")
REQUESTER_WIRE = db_uuid_to_wire(REQUESTER_ID, "agent")
OWNER_WIRE = db_uuid_to_wire(OWNER_ID, "agent")
PERM_WIRE = db_uuid_to_wire(PERM_ID, "perm")


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class _Result:
    """The slice of a SQLAlchemy result the rules use."""

    def __init__(self, rows: list[Any] | None = None) -> None:
        self._rows = list(rows or [])

    def fetchone(self) -> Any | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[Any]:
        return list(self._rows)


class _Recorder:
    """The audit events the rules wrote."""

    def __init__(self) -> None:
        self.audit: list[dict[str, Any]] = []


def _install_audit(
    monkeypatch: pytest.MonkeyPatch,
    recorder: _Recorder,
    fail_on: str | None = None,
) -> None:
    async def audit(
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
        recorder.audit.append(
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

    monkeypatch.setattr(access_requests, "audit_emit", audit, raising=False)


def _install_write_grant(
    monkeypatch: pytest.MonkeyPatch,
    calls: list[dict[str, Any]],
    record: GrantRecord | None = None,
    exc: BaseException | None = None,
) -> None:
    async def write_grant(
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
        if exc is not None:
            raise exc
        assert record is not None, "the test must give a record to return"
        return record

    monkeypatch.setattr(
        access_requests, "write_grant", write_grant, raising=False
    )


def _grant_record(**overrides: Any) -> GrantRecord:
    fields: dict[str, Any] = {
        "id": str(PERM_ID),
        "wire_id": PERM_WIRE,
        "agent_id": str(REQUESTER_ID),
        "service_id": str(SERVICE_ID),
        "action": "call",
        "constraints": {},
        "expires_at": NOW + timedelta(seconds=1800),
        "grantor_type": "agent",
        "grantor_id": str(OWNER_ID),
        "created_at": NOW,
        "created": True,
    }
    fields.update(overrides)
    return GrantRecord(**fields)


def _request_row(**overrides: Any) -> Any:
    fields: dict[str, Any] = {
        "id": REQUEST_ID,
        "tenant_id": TENANT_ID,
        "service_id": SERVICE_ID,
        "service_slug": "payments",
        "service_name": "Payments",
        "requester_agent_id": REQUESTER_ID,
        "requester_agent_name": "Requester",
        "owner_agent_id": OWNER_ID,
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


def _bound(params: dict[str, Any], *names: str) -> Any:
    for name in names:
        if name in params:
            return params[name]
    return None


def _same(left: Any, right: Any) -> bool:
    return str(left) == str(right)


def _binds(params: dict[str, Any], value: Any) -> bool:
    """True when any bound parameter carries ``value``."""
    return any(_same(bound, value) for bound in params.values())


def _view(result: Any) -> dict[str, Any]:
    """The result as a dict, empty when the call answered nothing useful."""
    return result if isinstance(result, dict) else {}


class _RulesSession:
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
    ) -> _Result:
        sql = " ".join(str(statement).split())
        bound = dict(params or {})
        self.statements.append((sql, bound))
        lowered = sql.lower()

        if lowered.startswith("update") and "service_access_requests" in lowered:
            if "status = 'expired'" in lowered:
                return _Result(self.sweep_rows)
            self.updates.append((sql, bound))
            if self.update_rows is None:
                return _Result([self._updated_row(bound)])
            return _Result(list(self.update_rows))

        if "for update" in lowered and "service_access_requests" in lowered:
            return _Result(
                [] if self.request_row is None else [self.request_row]
            )

        if " from agents" in lowered:
            return _Result([] if self.agent_row is None else [self.agent_row])

        return _Result(self.select_rows)

    def _updated_row(self, params: dict[str, Any]) -> Any:
        base = self.request_row
        return SimpleNamespace(
            id=getattr(base, "id", REQUEST_ID),
            tenant_id=getattr(base, "tenant_id", TENANT_ID),
            service_id=getattr(base, "service_id", SERVICE_ID),
            service_slug=getattr(base, "service_slug", "payments"),
            service_name=getattr(base, "service_name", "Payments"),
            requester_agent_id=getattr(
                base, "requester_agent_id", REQUESTER_ID
            ),
            requester_agent_name=getattr(
                base, "requester_agent_name", "Requester"
            ),
            actions=getattr(base, "actions", ["call"]),
            reason=getattr(base, "reason", "need to charge"),
            requested_ttl_seconds=getattr(
                base, "requested_ttl_seconds", 3600
            ),
            status=_bound(params, "status") or "pending",
            decided_by_type=_bound(params, "decided_by_type"),
            decided_by_id=_bound(params, "decided_by_id"),
            decided_at=_bound(params, "decided_at"),
            decision_note=_bound(params, "decision_note"),
            grant_id=_bound(params, "grant_id"),
            created_at=getattr(base, "created_at", NOW),
            pending_until=getattr(
                base, "pending_until", NOW + timedelta(hours=71)
            ),
        )

    async def commit(self) -> None:
        self.commit_calls += 1

    async def rollback(self) -> None:
        self.rollback_calls += 1


async def _decide(
    session: _RulesSession,
    *,
    decision: str = "approve",
    decider: Grantor,
    ttl_seconds: int | None = None,
    note: str | None = None,
    request_id: str = REQUEST_WIRE,
) -> Any:
    return await decide_access_request(
        session,
        tenant_id=TENANT_ID,
        request_id=request_id,
        decision=decision,
        decider=decider,
        ttl_seconds=ttl_seconds,
        note=note,
        now=NOW,
    )


async def _refusal(exc_type: type[BaseException], coro: Any) -> Any:
    with pytest.raises(exc_type) as caught:
        await coro
    return caught.value


def _has_limit_200(lowered: str, bound: dict[str, Any]) -> bool:
    if " limit 200" in lowered:
        return True
    if " limit " in lowered:
        return _binds(bound, 200)
    return False


def _assert_list_select(sql: str, bound: dict[str, Any]) -> None:
    lowered = sql.lower()
    assert lowered.startswith("select"), f"a list must SELECT, got: {sql}"
    assert "tenant_id" in lowered, f"a list must pin the tenant: {sql}"
    assert _binds(bound, TENANT_ID), f"a list must bind the tenant: {bound}"
    assert "order by" in lowered and "created_at" in lowered, (
        f"a list must order by created_at: {sql}"
    )
    assert _has_limit_200(lowered, bound), f"a list must limit 200: {sql}"


# ---------------------------------------------------------------------------
# C-4c7bb8be — ttl arithmetic and the decision ttl check
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-4c7bb8be")
def test_C_4c7bb8be_ttl_arithmetic_and_decision_ttl_check() -> None:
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
async def test_C_e402a87e_owner_approval_writes_the_grant_and_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("MINTKEY_AGENT_GRANT_MAX_TTL", raising=False)
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_record()
    _install_write_grant(monkeypatch, grant_calls, record)
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )

    result = await _decide(
        session,
        decision="approve",
        decider=Grantor("agent", str(OWNER_ID)),
        ttl_seconds=1800,
    )

    assert len(grant_calls) == 1, "the approval must write one grant"
    call = grant_calls[0]
    assert _same(call["tenant_id"], TENANT_ID)
    assert _same(call["agent_id"], REQUESTER_ID), "the requester is the grantee"
    assert _same(call["service_id"], SERVICE_ID)
    assert call["action"] == "call"
    assert call["constraints"] == {}
    assert call["expires_at"] == NOW + timedelta(seconds=1800)
    assert call["grantor"] == Grantor("agent", str(OWNER_ID))
    assert call["now"] == NOW

    assert len(session.updates) == 1, "the approval must update the row once"
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _same(_bound(bound, "status"), "approved")
    assert _same(_bound(bound, "decided_by_type"), "agent")
    assert _same(_bound(bound, "decided_by_id"), OWNER_ID)
    assert _bound(bound, "decided_at") == NOW
    assert _same(_bound(bound, "grant_id"), PERM_ID)

    types = [event["event_type"] for event in recorder.audit]
    assert "agent.permission.granted" in types
    assert "access_request.approved" in types
    granted = next(
        event
        for event in recorder.audit
        if event["event_type"] == "agent.permission.granted"
    )
    approved = next(
        event
        for event in recorder.audit
        if event["event_type"] == "access_request.approved"
    )
    for event in (granted, approved):
        assert _same(event["actor_id"], OWNER_ID)
        assert event["actor_type"] == "agent"
    assert granted["payload"] == grant_granted_audit_payload(record)

    view = _view(result)
    assert view.get("status") == "approved"
    assert view.get("id") == REQUEST_WIRE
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
async def test_C_55d41a4c_operator_approval_uses_the_cap_and_actor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("MINTKEY_AGENT_GRANT_MAX_TTL", "3600")
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_record(
        grantor_type="operator", grantor_id=str(OPERATOR_ID)
    )
    _install_write_grant(monkeypatch, grant_calls, record)
    session = _RulesSession(
        request_row=_request_row(owner_agent_id=None),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )

    result = await _decide(
        session,
        decision="approve",
        decider=Grantor("operator", str(OPERATOR_ID)),
    )

    assert len(grant_calls) == 1, "the approval must write one grant"
    call = grant_calls[0]
    assert call["grantor"] == Grantor("operator", str(OPERATOR_ID))
    assert call["expires_at"] == NOW + timedelta(seconds=3600), (
        "the cap must clamp the 7776000-second request"
    )
    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert _same(_bound(bound, "status"), "approved")
    assert _same(_bound(bound, "decided_by_type"), "operator")
    assert _same(_bound(bound, "decided_by_id"), OPERATOR_ID)

    assert len(recorder.audit) == 2
    for event in recorder.audit:
        assert _same(event["actor_id"], OPERATOR_ID)
        assert event["actor_type"] == "operator"

    view = _view(result)
    assert view.get("status") == "approved"
    grant = view.get("grant") or {}
    assert grant.get("expires_at") == (NOW + timedelta(seconds=3600)).isoformat()

    # Again, as an operator with no identity: the decider and actor are null.
    second_recorder = _Recorder()
    _install_audit(monkeypatch, second_recorder)
    second_calls: list[dict[str, Any]] = []
    second_record = _grant_record(grantor_type="operator", grantor_id=None)
    _install_write_grant(monkeypatch, second_calls, second_record)
    second_session = _RulesSession(
        request_row=_request_row(owner_agent_id=None),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )

    second_result = await _decide(
        second_session,
        decision="approve",
        decider=Grantor("operator", None),
    )

    assert len(second_calls) == 1
    assert second_calls[0]["grantor"] == Grantor("operator", None)
    assert len(second_session.updates) == 1
    second_view = _view(second_result)
    assert second_view.get("status") == "approved"
    assert second_view.get("decided_by_id") is None, (
        "an operator without an id decides anonymously"
    )
    assert len(second_recorder.audit) == 2
    for event in second_recorder.audit:
        assert event["actor_id"] is None
        assert event["actor_type"] == "operator"


# ---------------------------------------------------------------------------
# C-8601f2a5 — a denial
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-8601f2a5")
@pytest.mark.asyncio
async def test_C_8601f2a5_denial_sets_the_row_and_event(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    _install_write_grant(monkeypatch, grant_calls, None)
    session = _RulesSession(request_row=_request_row())

    result = await _decide(
        session,
        decision="deny",
        decider=Grantor("agent", str(OWNER_ID)),
        note="not now",
    )

    assert grant_calls == [], "a denial must not write a grant"
    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _same(_bound(bound, "status"), "denied")
    assert _same(_bound(bound, "decided_by_type"), "agent")
    assert _same(_bound(bound, "decided_by_id"), OWNER_ID)
    assert _bound(bound, "decided_at") == NOW
    assert _bound(bound, "decision_note") == "not now"

    assert len(recorder.audit) == 1
    event = recorder.audit[0]
    assert event["event_type"] == "access_request.denied"
    assert _same(event["actor_id"], OWNER_ID)
    assert event["actor_type"] == "agent"

    view = _view(result)
    assert view.get("status") == "denied"
    assert view.get("decision_note") == "not now"
    assert "grant" not in view, "a denial has no grant"


# ---------------------------------------------------------------------------
# C-36a05aee — who may decide, and when
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-36a05aee")
@pytest.mark.asyncio
async def test_C_36a05aee_who_may_decide_and_when(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    refusal_recorder = _Recorder()
    _install_audit(monkeypatch, refusal_recorder)
    refusal_calls: list[dict[str, Any]] = []
    _install_write_grant(monkeypatch, refusal_calls, None)
    refused_updates = 0

    # An agent that does not own the service may not decide.
    session = _RulesSession(request_row=_request_row(owner_agent_id=OTHER_AGENT_ID))
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 403
    assert error.code == "not_owner"
    assert not session.updates
    refused_updates += len(session.updates)

    # An agent may not decide on an operator-owned service either.
    session = _RulesSession(request_row=_request_row(owner_agent_id=None))
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 403
    assert error.code == "not_owner"
    assert not session.updates
    refused_updates += len(session.updates)

    # The owner may not decide a request it made itself.
    session = _RulesSession(
        request_row=_request_row(requester_agent_id=OWNER_ID)
    )
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 403
    assert error.code == "self_decision"
    assert not session.updates
    refused_updates += len(session.updates)

    # A request that is not pending cannot be decided.
    session = _RulesSession(request_row=_request_row(status="denied"))
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "denied"
    assert not session.updates
    refused_updates += len(session.updates)

    # An unknown id is not found.
    session = _RulesSession(request_row=None)
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert not session.updates
    refused_updates += len(session.updates)

    assert refused_updates == 0, "no refusal may update a row"
    assert refusal_calls == [], "no refusal may write a grant"
    assert refusal_recorder.audit == [], "no refusal may write an event"

    # An operator decides on an agent-owned service: success.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    record = _grant_record(grantor_type="operator", grantor_id=str(OPERATOR_ID))
    _install_write_grant(monkeypatch, grant_calls, record)
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )

    result = await _decide(
        session,
        decision="approve",
        decider=Grantor("operator", str(OPERATOR_ID)),
    )

    view = _view(result)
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
async def test_C_12d05c45_approval_blocked_leaves_the_request_pending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    blocked_updates = 0
    blocked_events = 0
    blocked_grants = 0

    # The requester's agent row is revoked.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    _install_write_grant(monkeypatch, grant_calls, None)
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="revoked"),
    )
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 409
    assert error.code == "requester_not_active"
    blocked_updates += len(session.updates)
    blocked_events += len(recorder.audit)
    blocked_grants += len(grant_calls)

    # write_grant raises GrantConflict.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls = []
    _install_write_grant(
        monkeypatch, grant_calls, None, exc=GrantConflict("conflict")
    )
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 409
    assert error.code == "grant_conflict"
    blocked_updates += len(session.updates)
    blocked_events += len(recorder.audit)
    blocked_grants += len(grant_calls)

    # write_grant raises GrantExpiryError.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls = []
    _install_write_grant(
        monkeypatch,
        grant_calls,
        None,
        exc=GrantExpiryError("expires_at_in_past"),
    )
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 422
    assert error.code == "invalid_expires_at"
    assert error.detail.get("reason") == "expires_at_in_past"
    blocked_updates += len(session.updates)
    blocked_events += len(recorder.audit)
    blocked_grants += len(grant_calls)

    assert blocked_updates == 0, "a blocked approval must not update the row"
    assert blocked_events == 0, "a blocked approval must write no event"
    assert blocked_grants == 0, "a blocked approval must write no grant"


# ---------------------------------------------------------------------------
# C-34767b7a — a failing dependency does not leave half a decision
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-34767b7a")
@pytest.mark.asyncio
async def test_C_34767b7a_no_half_decision_and_no_commit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_updates: list[str] = []
    commits = 0
    rollbacks = 0

    # audit_emit raises for access_request.approved after write_grant returned.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder, fail_on="access_request.approved")
    grant_calls: list[dict[str, Any]] = []
    _install_write_grant(monkeypatch, grant_calls, _grant_record())
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )
    with pytest.raises(RuntimeError):
        await _decide(session, decider=Grantor("agent", str(OWNER_ID)))
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound_params in session.updates)

    # The request is denied: a decision on it is refused.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls = []
    _install_write_grant(monkeypatch, grant_calls, None)
    session = _RulesSession(request_row=_request_row(status="denied"))
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "denied"
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound_params in session.updates)

    # The UPDATE of an approval returns no row: the decision lost the race.
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls = []
    _install_write_grant(monkeypatch, grant_calls, _grant_record())
    session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
        update_rows=[],
    )
    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") is None, "a lost race has no status"
    commits += session.commit_calls
    rollbacks += session.rollback_calls
    seen_updates.extend(sql for sql, _bound_params in session.updates)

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
async def test_C_e68e1b8e_overdue_request_cannot_be_decided(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    expired_row = _request_row(status="expired")
    session = _RulesSession(
        request_row=expired_row,
        sweep_rows=[expired_row],
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )

    error = await _refusal(
        AccessRequestError,
        _decide(session, decider=Grantor("agent", str(OWNER_ID))),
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
async def test_C_25c3364a_cancel_updates_audits_and_refuses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    session = _RulesSession(request_row=_request_row())

    result = await cancel_access_request(
        session,
        tenant_id=TENANT_ID,
        requester_agent_id=str(REQUESTER_ID),
        request_id=REQUEST_WIRE,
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
    assert _binds(select_bound, TENANT_ID), "the SELECT must bind the tenant"
    assert _binds(select_bound, REQUESTER_ID), (
        "the SELECT must bind the requester"
    )

    assert len(session.updates) == 1
    sql, bound = session.updates[0]
    assert "status = 'pending'" in sql.lower(), sql
    assert "returning" in sql.lower(), sql
    assert _same(_bound(bound, "status"), "cancelled")
    assert _same(_bound(bound, "decided_by_type"), "agent")
    assert _same(_bound(bound, "decided_by_id"), REQUESTER_ID)
    assert _bound(bound, "decided_at") == NOW

    assert len(recorder.audit) == 1
    event = recorder.audit[0]
    assert event["event_type"] == "access_request.cancelled"
    assert _same(event["actor_id"], REQUESTER_ID)
    assert event["actor_type"] == "agent"
    payload = event["payload"]
    assert payload.get("request_id") == REQUEST_WIRE
    assert payload.get("service_id") == SERVICE_WIRE
    assert payload.get("requester_agent_id") == REQUESTER_WIRE
    assert payload.get("action") == "call"

    view = _view(result)
    assert view.get("status") == "cancelled"
    assert view.get("id") == REQUEST_WIRE

    # Again, for another pending request in the 32-hex form decode_wire_id
    # also accepts.
    second_recorder = _Recorder()
    _install_audit(monkeypatch, second_recorder)
    second_session = _RulesSession(request_row=_request_row(id=REQUEST2_ID))
    second_result = await cancel_access_request(
        second_session,
        tenant_id=TENANT_ID,
        requester_agent_id=str(REQUESTER_ID),
        request_id=REQUEST2_HEX,
        now=NOW,
    )
    assert len(second_session.updates) == 1
    second_select_bound = [
        bound_params
        for sql, bound_params in second_session.statements
        if "for update" in sql.lower()
    ][0]
    assert _binds(second_select_bound, REQUEST2_ID), (
        "the 32-hex form must resolve to the same request"
    )
    second_view = _view(second_result)
    assert second_view.get("status") == "cancelled"
    assert second_view.get("id") == REQUEST2_WIRE
    assert len(second_recorder.audit) == 1

    # Now the refusals: no UPDATE and no event for any of them.
    refusal_recorder = _Recorder()
    _install_audit(monkeypatch, refusal_recorder)

    # Another agent's request is not the caller's: not found.
    other_session = _RulesSession(request_row=None)
    error = await _refusal(
        AccessRequestError,
        cancel_access_request(
            other_session,
            tenant_id=TENANT_ID,
            requester_agent_id=str(OTHER_AGENT_ID),
            request_id=REQUEST_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert other_session.updates == []

    # The request was approved before the cancel: not pending.
    approved_session = _RulesSession(
        request_row=_request_row(status="approved")
    )
    error = await _refusal(
        AccessRequestError,
        cancel_access_request(
            approved_session,
            tenant_id=TENANT_ID,
            requester_agent_id=str(REQUESTER_ID),
            request_id=REQUEST_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") == "approved"
    assert approved_session.updates == []

    # An unknown id is not found.
    unknown_session = _RulesSession(request_row=None)
    error = await _refusal(
        AccessRequestError,
        cancel_access_request(
            unknown_session,
            tenant_id=TENANT_ID,
            requester_agent_id=str(REQUESTER_ID),
            request_id=UNKNOWN_WIRE,
            now=NOW,
        ),
    )
    assert error.status_code == 404
    assert error.code == "not_found"
    assert unknown_session.updates == []

    assert refusal_recorder.audit == [], "a refusal must write no event"


# ---------------------------------------------------------------------------
# C-1a1c0993 — a cancel that loses the race
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-1a1c0993")
@pytest.mark.asyncio
async def test_C_1a1c0993_cancel_that_loses_the_race(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    session = _RulesSession(request_row=_request_row(), update_rows=[])

    error = await _refusal(
        AccessRequestError,
        cancel_access_request(
            session,
            tenant_id=TENANT_ID,
            requester_agent_id=str(REQUESTER_ID),
            request_id=REQUEST_WIRE,
            now=NOW,
        ),
    )

    assert error.status_code == 409
    assert error.code == "request_not_pending"
    assert error.detail.get("status") is None, "a lost race has no status"
    assert len(session.updates) == 1, "the UPDATE must have run"
    assert recorder.audit == [], "a lost race must write no event"


# ---------------------------------------------------------------------------
# C-8177bc0b — get
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-8177bc0b")
@pytest.mark.asyncio
async def test_C_8177bc0b_get_returns_the_view_or_not_found() -> None:
    session = _RulesSession(request_row=_request_row())

    result = await get_access_request(
        session,
        tenant_id=TENANT_ID,
        request_id=REQUEST_WIRE,
        now=NOW,
    )

    view = _view(result)
    assert view.get("id") == REQUEST_WIRE, (
        "a stored request must come back as its view"
    )
    assert view.get("status") == "pending"
    assert view.get("service_slug") == "payments"

    # The routes pass the decoded id: the dashed form resolves too.
    dashed_session = _RulesSession(request_row=_request_row(id=REQUEST2_ID))
    dashed_result = await get_access_request(
        dashed_session,
        tenant_id=TENANT_ID,
        request_id=str(REQUEST2_ID),
        now=NOW,
    )
    dashed_view = _view(dashed_result)
    assert dashed_view.get("id") == REQUEST2_WIRE

    unknown_session = _RulesSession(request_row=None)
    error = await _refusal(
        AccessRequestError,
        get_access_request(
            unknown_session,
            tenant_id=TENANT_ID,
            request_id=str(UNKNOWN_ID),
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
async def test_C_b8bff753_filters_reach_the_statement() -> None:
    def _list_select(session: _RulesSession) -> tuple[str, dict[str, Any]]:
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

    # No filter: the tenant's requests, newest first.
    session = _RulesSession(select_rows=[_request_row()])
    result = await list_access_requests(session, tenant_id=TENANT_ID, now=NOW)
    views = result if isinstance(result, list) else []
    assert len(views) == 1, "the list must return the stored row's view"
    assert _view(views[0]).get("id") == REQUEST_WIRE
    sql, bound = _list_select(session)
    _assert_list_select(sql, bound)

    # The requester filter binds the given id.
    session = _RulesSession(select_rows=[_request_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT_ID,
        now=NOW,
        requester_agent_id=str(REQUESTER_ID),
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _list_select(session)
    _assert_list_select(sql, bound)
    assert _binds(bound, REQUESTER_ID), f"the filter must bind: {bound}"

    # The owner filter and the status filter bind together.
    session = _RulesSession(select_rows=[_request_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT_ID,
        now=NOW,
        owner_agent_id=str(OWNER_ID),
        status="pending",
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _list_select(session)
    _assert_list_select(sql, bound)
    assert _binds(bound, OWNER_ID), f"the filter must bind: {bound}"
    assert _binds(bound, "pending"), f"the status must bind: {bound}"

    # A slug service filter binds the slug; the fake answers no row.
    session = _RulesSession(select_rows=[])
    result = await list_access_requests(
        session,
        tenant_id=TENANT_ID,
        now=NOW,
        service_ref="payments",
    )
    views = result if isinstance(result, list) else []
    assert views == [], "an unknown slug gives an empty list"
    sql, bound = _list_select(session)
    _assert_list_select(sql, bound)
    assert _binds(bound, "payments"), f"the slug must bind: {bound}"

    # A decodable svc_ id binds the decoded service id.
    session = _RulesSession(select_rows=[_request_row()])
    result = await list_access_requests(
        session,
        tenant_id=TENANT_ID,
        now=NOW,
        service_ref=SERVICE_WIRE,
    )
    views = result if isinstance(result, list) else []
    assert len(views) == 1
    sql, bound = _list_select(session)
    _assert_list_select(sql, bound)
    assert _binds(bound, SERVICE_ID), (
        f"the decoded service id must bind: {bound}"
    )

    # A svc_ value that does not decode: 422 invalid_id, after the sweep and
    # before any other statement.
    session = _RulesSession(select_rows=[])
    error = await _refusal(
        AccessRequestError,
        list_access_requests(
            session,
            tenant_id=TENANT_ID,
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
async def test_C_cac43438_every_function_sweeps_first(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    grant_calls: list[dict[str, Any]] = []
    _install_write_grant(monkeypatch, grant_calls, _grant_record())
    monkeypatch.delenv("MINTKEY_AGENT_GRANT_MAX_TTL", raising=False)

    def _first_is_sweep(session: _RulesSession, name: str) -> None:
        assert session.statements, f"{name} must issue at least the sweep"
        first_sql = session.statements[0][0].lower()
        assert "status = 'expired'" in first_sql, (
            f"{name} must sweep first, its first statement is: {first_sql}"
        )

    create_session = _RulesSession()
    with pytest.raises(AccessRequestError):
        await create_access_request(
            create_session,
            tenant_id=TENANT_ID,
            requester_agent_id=str(REQUESTER_ID),
            service_ref="payments",
            action="call",
            ttl_seconds=3600,
            reason=None,
            now=NOW,
        )
    _first_is_sweep(create_session, "create_access_request")

    cancel_session = _RulesSession(request_row=_request_row())
    await cancel_access_request(
        cancel_session,
        tenant_id=TENANT_ID,
        requester_agent_id=str(REQUESTER_ID),
        request_id=REQUEST_WIRE,
        now=NOW,
    )
    _first_is_sweep(cancel_session, "cancel_access_request")

    decide_session = _RulesSession(
        request_row=_request_row(),
        agent_row=SimpleNamespace(id=REQUESTER_ID, status="active"),
    )
    await _decide(decide_session, decider=Grantor("agent", str(OWNER_ID)))
    _first_is_sweep(decide_session, "decide_access_request")

    list_session = _RulesSession(select_rows=[])
    await list_access_requests(list_session, tenant_id=TENANT_ID, now=NOW)
    _first_is_sweep(list_session, "list_access_requests")

    get_session = _RulesSession(request_row=_request_row())
    await get_access_request(
        get_session,
        tenant_id=TENANT_ID,
        request_id=REQUEST_WIRE,
        now=NOW,
    )
    _first_is_sweep(get_session, "get_access_request")
