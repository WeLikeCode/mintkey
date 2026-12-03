"""Unit tests: the access-request rules of task 3.1.

Covered scenarios of ``agent-access-requests``:

  - "Pending requests end after 72 hours" › overdue requests expire once:
    the sweep returns the count, writes one ``access_request.expired`` event
    per returned row with actor type ``system`` and the request, service and
    requester in wire form, and writes nothing when no row is returned;
  - "An agent asks for access to a service" › a request is created: one
    INSERT binds the tenant, service, requester, action, stripped reason, TTL,
    pending status and ``now + 72h``, one ``access_request.created`` event
    names the requester and the view is pending with null decision fields;
  - › a request by service id, and refusals in order: a decodable ``svc_`` id
    inserts with a null reason; ``svc_xyz``, an unknown slug, an owned service,
    a live grant and a pending request give the stated refusals and write
    nothing;
  - › the one-pending rule at the database: an ``IntegrityError`` is the 409
    ``request_pending`` refusal and writes no event;
  - › the view: agent and operator deciders use their wire form, a request
    without decision attributes reads every decision field as null, and every
    id/timestamp is rendered.

The fake session answers the sweep UPDATE, the service, grant and pending
SELECTs and the INSERT by substring; the audit chokepoint is patched so the
test can read the events without a real audit chain.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md`
    — Pending requests end after 72 hours; An agent asks for access to a service
  - `openspec/changes/agent-access-requests/design.md` — D1, D2, D4, D5
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy.exc import IntegrityError

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.services import access_requests  # noqa: E402
from admin_api.services.access_requests import (  # noqa: E402
    AccessRequestError,
    access_request_view,
    create_access_request,
    expire_pending_requests,
)
from admin_api.utils.wire_ids import db_uuid_to_wire  # noqa: E402

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
REQUESTER_ID = UUID("00000000-0000-0000-0000-0000000000a1")
OWNER_ID = UUID("00000000-0000-0000-0000-0000000000a2")
DECIDER_ID = UUID("00000000-0000-0000-0000-0000000000a3")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")
REQUEST_ID = UUID("00000000-0000-0000-0000-0000000000b1")
PENDING_ID = UUID("00000000-0000-0000-0000-0000000000b2")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000c1")
OPERATOR_ID = UUID("00000000-0000-0000-0000-0000000000c2")

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
EXPIRY_SECONDS = 259_200

INCOMING_WIRE = db_uuid_to_wire(SERVICE_ID, "svc")
REQUESTER_WIRE = db_uuid_to_wire(REQUESTER_ID, "agent")
OWNER_WIRE = db_uuid_to_wire(OWNER_ID, "agent")

VIEW_KEYS = {
    "id",
    "service_id",
    "service_slug",
    "service_name",
    "requester_agent_id",
    "requester_agent_name",
    "actions",
    "reason",
    "requested_ttl_seconds",
    "status",
    "decided_by_type",
    "decided_by_id",
    "decided_at",
    "decision_note",
    "grant_id",
    "created_at",
    "pending_until",
}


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
    monkeypatch: pytest.MonkeyPatch, recorder: _Recorder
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

    monkeypatch.setattr(
        access_requests, "audit_emit", audit, raising=False
    )


def _service_row(
    *, owner: UUID | None = OWNER_ID, slug: str = "payments", name: str = "Payments"
) -> Any:
    return SimpleNamespace(
        id=SERVICE_ID,
        tenant_id=TENANT_ID,
        slug=slug,
        name=name,
        owner_agent_id=owner,
        status="active",
    )


def _bound(params: dict[str, Any], *names: str) -> Any:
    for name in names:
        if name in params:
            return params[name]
    return None


def _same(left: Any, right: Any) -> bool:
    return str(left) == str(right)


class _ExpireSession:
    """A fake session whose UPDATE returns batches of rows, then none."""

    def __init__(self, batches: list[list[Any]]) -> None:
        self.batches = list(batches)
        self.statements: list[tuple[str, dict[str, Any]]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        sql = " ".join(str(statement).split())
        self.statements.append((sql, dict(params or {})))
        rows = self.batches.pop(0) if self.batches else []
        return _Result(rows)


class _CreateSession:
    """A fake session over the service, grant, pending row and the INSERT."""

    def __init__(
        self,
        *,
        service_row: Any | None = None,
        grant_row: Any | None = None,
        pending_row: Any | None = None,
        insert_error: BaseException | None = None,
    ) -> None:
        self.service_row = service_row
        self.grant_row = grant_row
        self.pending_row = pending_row
        self.insert_error = insert_error
        self.statements: list[tuple[str, dict[str, Any]]] = []
        self.inserts: list[dict[str, Any]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        sql = " ".join(str(statement).split())
        bound = dict(params or {})
        self.statements.append((sql, bound))
        lowered = sql.lower()

        if "insert into service_access_requests" in lowered:
            self.inserts.append(bound)
            if self.insert_error is not None:
                raise self.insert_error
            return _Result([self._inserted_row(bound)])

        if "service_access_requests" in lowered:
            if lowered.lstrip().startswith("update"):
                return _Result()
            return _Result([] if self.pending_row is None else [self.pending_row])

        if "permission_grants" in lowered:
            return _Result([] if self.grant_row is None else [self.grant_row])

        if "services" in lowered:
            return _Result([] if self.service_row is None else [self.service_row])

        return _Result()

    def _inserted_row(self, params: dict[str, Any]) -> Any:
        actions = _bound(params, "actions")
        if actions is None:
            action = _bound(params, "action")
            actions = [action] if action is not None else ["call"]
        service_row = self.service_row
        return SimpleNamespace(
            id=_bound(params, "id", "request_id") or REQUEST_ID,
            service_id=_bound(params, "service_id", "sid") or SERVICE_ID,
            requester_agent_id=(
                _bound(params, "requester_agent_id", "requester_id", "agent_id")
                or REQUESTER_ID
            ),
            actions=actions,
            reason=_bound(params, "reason"),
            requested_ttl_seconds=(
                _bound(params, "requested_ttl_seconds", "ttl_seconds") or 0
            ),
            status=_bound(params, "status") or "pending",
            decided_by_type=None,
            decided_by_id=None,
            decided_at=None,
            decision_note=None,
            grant_id=None,
            created_at=_bound(params, "created_at") or NOW,
            pending_until=(
                _bound(params, "pending_until")
                or NOW + timedelta(seconds=EXPIRY_SECONDS)
            ),
            service_slug=(
                service_row.slug if service_row is not None else "payments"
            ),
            service_name=(
                service_row.name if service_row is not None else "Payments"
            ),
            requester_agent_name="Requester",
        )


async def _create(
    session: _CreateSession,
    *,
    service_ref: str = "payments",
    action: str = "call",
    ttl_seconds: int = 3600,
    reason: str | None = None,
) -> dict[str, Any]:
    return await create_access_request(
        session,
        tenant_id=TENANT_ID,
        requester_agent_id=str(REQUESTER_ID),
        service_ref=service_ref,
        action=action,
        ttl_seconds=ttl_seconds,
        reason=reason,
        now=NOW,
    )


async def _create_refusal(
    session: _CreateSession, **overrides: Any
) -> AccessRequestError:
    with pytest.raises(AccessRequestError) as caught:
        await _create(session, **overrides)
    return caught.value


# ---------------------------------------------------------------------------
# C-57f16681 — overdue requests expire once
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-57f16681")
@pytest.mark.asyncio
async def test_C_57f16681_overdue_requests_expire_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)

    first = SimpleNamespace(
        id=REQUEST_ID,
        service_id=SERVICE_ID,
        requester_agent_id=REQUESTER_ID,
        actions=["call"],
        pending_until=NOW - timedelta(hours=1),
    )
    second = SimpleNamespace(
        id=PENDING_ID,
        service_id=SERVICE_ID,
        requester_agent_id=REQUESTER_ID,
        actions=["call"],
        pending_until=NOW - timedelta(hours=2),
    )
    session = _ExpireSession([[first, second], []])

    count = await expire_pending_requests(
        session,
        TENANT_ID,
        NOW,
    )

    assert count == 2
    assert len(recorder.audit) == 2
    for event, row in zip(recorder.audit, (first, second)):
        assert event["event_type"] == "access_request.expired"
        assert event["actor_type"] == "system"
        assert event["actor_id"] is None
        assert event["target_type"] == "access_request"
        payload = event["payload"]
        assert payload["request_id"] == db_uuid_to_wire(row.id, "areq")
        assert payload["service_id"] == INCOMING_WIRE
        assert payload["requester_agent_id"] == REQUESTER_WIRE
        assert payload["action"] == "call"
        assert payload["pending_until"] == row.pending_until.isoformat()

    again = await expire_pending_requests(
        session,
        TENANT_ID,
        NOW,
    )

    assert again == 0
    assert len(recorder.audit) == 2
    expired_sql = " ".join(sql.lower() for sql, _ in session.statements)
    assert "status = 'expired'" in expired_sql
    expired_updates = [
        (sql, params)
        for sql, params in session.statements
        if "status = 'expired'" in sql.lower()
    ]
    assert len(expired_updates) == 2
    for _sql, params in expired_updates:
        assert _same(params.get("tid", params.get("tenant_id")), TENANT_ID)
        assert params.get("now") == NOW


# ---------------------------------------------------------------------------
# C-063c5e76 — a request is created
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-063c5e76")
@pytest.mark.asyncio
async def test_C_063c5e76_a_request_is_created(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    session = _CreateSession(service_row=_service_row())

    view = await _create(
        session,
        service_ref="payments",
        action="call",
        ttl_seconds=3600,
        reason="  need to charge  ",
    )

    assert len(session.inserts) == 1
    bound = session.inserts[0]
    assert _same(_bound(bound, "tenant_id", "tid"), TENANT_ID)
    assert _same(_bound(bound, "service_id", "sid"), SERVICE_ID)
    assert _same(
        _bound(bound, "requester_agent_id", "requester_id", "agent_id"),
        REQUESTER_ID,
    )
    assert _bound(bound, "actions", "action") == ["call"]
    assert _bound(bound, "reason") == "need to charge"
    assert _bound(bound, "requested_ttl_seconds", "ttl_seconds") == 3600
    assert _bound(bound, "status") == "pending"
    assert _bound(bound, "pending_until") == NOW + timedelta(
        seconds=EXPIRY_SECONDS
    )
    request_id = _bound(bound, "id", "request_id")
    assert request_id is not None, "the INSERT must bind the new request id"
    assert UUID(str(request_id)), "the request id must be a UUID"

    assert len(recorder.audit) == 1
    event = recorder.audit[0]
    assert event["event_type"] == "access_request.created"
    assert _same(event["actor_id"], REQUESTER_ID)
    assert event["actor_type"] == "agent"
    assert event["target_type"] == "access_request"
    payload = event["payload"]
    assert payload["request_id"] == db_uuid_to_wire(request_id, "areq")
    assert payload["service_id"] == INCOMING_WIRE
    assert payload["requester_agent_id"] == REQUESTER_WIRE
    assert payload["action"] == "call"
    assert payload["requested_ttl_seconds"] == 3600

    assert view["status"] == "pending"
    assert view["id"] == db_uuid_to_wire(request_id, "areq")
    for field in (
        "decided_by_type",
        "decided_by_id",
        "decided_at",
        "decision_note",
        "grant_id",
    ):
        assert view[field] is None


# ---------------------------------------------------------------------------
# C-670260c1 — a request by service id, and refusals in order
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-670260c1")
@pytest.mark.asyncio
async def test_C_670260c1_request_by_service_id_inserts_with_null_reason(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    session = _CreateSession(service_row=_service_row())

    view = await _create(session, service_ref=INCOMING_WIRE, reason="   ")

    assert len(session.inserts) == 1
    bound = session.inserts[0]
    assert _bound(bound, "reason") is None
    assert _bound(bound, "actions", "action") == ["call"]
    assert view["status"] == "pending"
    assert len(recorder.audit) == 1
    assert recorder.audit[0]["event_type"] == "access_request.created"


@pytest.mark.l4("C-670260c1")
@pytest.mark.asyncio
async def test_C_670260c1_refusals_in_order_write_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)

    invalid_session = _CreateSession(service_row=None)
    invalid_id = await _create_refusal(
        invalid_session, service_ref="svc_xyz"
    )
    assert invalid_id.status_code == 422
    assert invalid_id.code == "invalid_id"
    assert invalid_id.detail["field"] == "service_id"
    assert not invalid_session.inserts

    missing_session = _CreateSession(service_row=None)
    missing = await _create_refusal(missing_session, service_ref="no-such-service")
    assert missing.status_code == 404
    assert missing.code == "not_found"
    assert not missing_session.inserts

    owned_session = _CreateSession(service_row=_service_row(owner=REQUESTER_ID))
    owned = await _create_refusal(owned_session)
    assert owned.status_code == 422
    assert owned.code == "invalid_request"
    assert owned.detail["reason"] == "own_service"
    assert not owned_session.inserts

    live_grant_session = _CreateSession(
        service_row=_service_row(),
        grant_row=SimpleNamespace(
            id=PERM_ID,
            expires_at=NOW + timedelta(days=1),
        ),
    )
    already_granted = await _create_refusal(live_grant_session)
    assert already_granted.status_code == 409
    assert already_granted.code == "already_granted"
    assert not live_grant_session.inserts

    pending_session = _CreateSession(
        service_row=_service_row(),
        pending_row=SimpleNamespace(
            id=PENDING_ID,
            status="pending",
            pending_until=NOW + timedelta(hours=1),
        ),
    )
    pending = await _create_refusal(pending_session)
    assert pending.status_code == 409
    assert pending.code == "request_pending"
    assert pending.detail["request_id"] == db_uuid_to_wire(PENDING_ID, "areq")
    assert not pending_session.inserts

    assert recorder.audit == []


# ---------------------------------------------------------------------------
# C-843d961e — the one-pending rule at the database
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-843d961e")
@pytest.mark.asyncio
async def test_C_843d961e_integrity_error_is_request_pending(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_audit(monkeypatch, recorder)
    session = _CreateSession(
        service_row=_service_row(),
        insert_error=IntegrityError(
            "INSERT INTO service_access_requests", {}, Exception("duplicate")
        ),
    )

    refusal = await _create_refusal(session)

    assert refusal.status_code == 409
    assert refusal.code == "request_pending"
    assert len(session.inserts) == 1
    assert recorder.audit == []


# ---------------------------------------------------------------------------
# C-103eae67 — the view
# ---------------------------------------------------------------------------


def _request_row(**overrides: Any) -> Any:
    fields: dict[str, Any] = {
        "id": REQUEST_ID,
        "service_id": SERVICE_ID,
        "service_slug": "payments",
        "service_name": "Payments",
        "requester_agent_id": REQUESTER_ID,
        "requester_agent_name": "Requester",
        "actions": ["call"],
        "reason": "need to charge",
        "requested_ttl_seconds": 3600,
        "status": "approved",
        "created_at": NOW - timedelta(hours=1),
        "pending_until": NOW + timedelta(hours=71),
    }
    fields.update(overrides)
    return SimpleNamespace(**fields)


@pytest.mark.l4("C-103eae67")
def test_C_103eae67_view_maps_deciders_and_nulls() -> None:
    agent_decided = access_request_view(
        _request_row(
            decided_by_type="agent",
            decided_by_id=DECIDER_ID,
            decided_at=NOW,
            decision_note="ok",
            grant_id=PERM_ID,
        )
    )

    assert set(agent_decided) == VIEW_KEYS
    assert agent_decided["id"] == db_uuid_to_wire(REQUEST_ID, "areq")
    assert agent_decided["decided_by_id"] == db_uuid_to_wire(DECIDER_ID, "agent")
    assert agent_decided["grant_id"] == db_uuid_to_wire(PERM_ID, "perm")
    assert agent_decided["decided_at"] == NOW.isoformat()
    assert agent_decided["created_at"] == (NOW - timedelta(hours=1)).isoformat()
    assert agent_decided["pending_until"] == (NOW + timedelta(hours=71)).isoformat()

    operator_decided = access_request_view(
        _request_row(
            status="denied",
            decided_by_type="operator",
            decided_by_id=OPERATOR_ID,
            decided_at=NOW,
            decision_note=None,
            grant_id=None,
        )
    )

    assert operator_decided["id"] == db_uuid_to_wire(REQUEST_ID, "areq")
    assert operator_decided["decided_by_id"] == str(OPERATOR_ID)
    assert operator_decided["decided_at"] == NOW.isoformat()
    assert operator_decided["created_at"] == (NOW - timedelta(hours=1)).isoformat()
    assert operator_decided["pending_until"] == (
        NOW + timedelta(hours=71)
    ).isoformat()

    undecided = access_request_view(_request_row(status="pending"))

    assert undecided["id"] == db_uuid_to_wire(REQUEST_ID, "areq")
    for field in (
        "decided_by_type",
        "decided_by_id",
        "decided_at",
        "decision_note",
        "grant_id",
    ):
        assert undecided[field] is None, f"a missing {field} must read as null"
    assert undecided["created_at"] == (NOW - timedelta(hours=1)).isoformat()
    assert undecided["pending_until"] == (NOW + timedelta(hours=71)).isoformat()
