"""Unit tests: an owner gives time-boxed access (the agent create route).

Task 2.1 of agent-granted-access. The six scenarios of "An owner gives
time-boxed access" decide:

  1. a valid body for an owned service and an active grantee answers 201,
     ``write_grant`` ran once with the principal's tenant, the grantee's and
     service's DB ids, action ``call``, the constraints dict, an agent grantor
     and ``expires_at == its now + ttl``; the tenant context ran first and one
     ``agent.permission.granted`` event names the caller as actor;
  2. the configured cap accepts a TTL equal to it and refuses one second more
     with the agent 422 body (and no INSERT and no event);
  3. an identical live grant answers 200 with the view and a conflict answers
     409, neither writing an event;
  4. through the real write path a live row with another expiry is 409 (no
     INSERT, no event) and no row is 201, both after the advisory lock;
  5. a service owned by another agent or by an operator is 403, a service of
     another tenant or an unknown slug is 404, and nothing is written;
  6. a refused body answers the one 422 validation body without echoing the
     input, and a refused grantee answers the target error, nothing written.

The route is called directly from a small test app (the production router is
not part of this task); the fake session used by the real-write-path scenarios
answers the advisory lock, the live-row SELECT and the INSERT like the grant
tests of ``grant-expiry`` do.

Sources:
  - `openspec/changes/agent-granted-access/spec.md` — An owner gives
    time-boxed access
  - `openspec/changes/agent-granted-access/design.md` — D2, D3, D5, D6, D7,
    D9, D12
"""

# ruff: noqa: E402 — the service packages are imported after sys.path setup.
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.api import agent_grants
from admin_api.auth.agent_principal import (
    AgentApiError,
    AgentPrincipal,
    agent_api_error_handler,
)
from admin_api.services.grants import GrantConflict, GrantRecord
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-0000000000a1")
GRANTEE_ID = UUID("00000000-0000-0000-0000-0000000000a2")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000b1")

NOW = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
CAP_ENV = "MINTKEY_AGENT_GRANT_MAX_TTL"
RATE_LIMIT = {"rate_limit": {"requests_per_second": 10, "burst": 20}}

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


# ---------------------------------------------------------------------------
# Fakes
# ---------------------------------------------------------------------------


class _Result:
    """The slice of a SQLAlchemy result the handlers and ``write_grant`` use."""

    def __init__(self, row: Any | None = None) -> None:
        self._row = row

    def fetchone(self) -> Any | None:
        return self._row

    def fetchall(self) -> list[Any]:
        return [] if self._row is None else [self._row]


class _PlainSession:
    """A session that records statements and answers nothing."""

    def __init__(self) -> None:
        self.statements: list[tuple[str, dict[str, Any]]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        self.statements.append((" ".join(str(statement).split()), dict(params or {})))
        return _Result()

    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None

    async def flush(self) -> None:
        return None


class _GrantSession(_PlainSession):
    """A fake session over one live row, enough for the real ``write_grant``.

    The advisory lock answers empty, the ``permission_grants`` SELECT returns
    ``existing`` (or none), the INSERT is recorded and the DELETE drops the
    existing row. ``set_tenant_context`` is patched by the tests, so the
    advisory lock is the first statement of the write path.
    """

    def __init__(self, existing: Any | None = None) -> None:
        super().__init__()
        self.existing = existing
        self.inserts: list[dict[str, Any]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        sql = " ".join(str(statement).split())
        bound = dict(params or {})
        self.statements.append((sql, bound))
        lowered = sql.lower()

        if "pg_advisory_xact_lock" in lowered:
            return _Result()
        if lowered.lstrip().startswith("select") and "from permission_grants" in lowered:
            return _Result(self.existing)
        if "delete from permission_grants" in lowered:
            self.existing = None
            return _Result()
        if "insert into permission_grants" in lowered:
            self.inserts.append(bound)
            return _Result()
        return _Result()


class _Recorder:
    """The calls the route makes to the shared helpers, in order."""

    def __init__(self) -> None:
        self.order: list[str] = []
        self.set_tenant: list[Any] = []
        self.audit: list[dict[str, Any]] = []
        self.write: list[dict[str, Any]] = []
        self.notify: list[tuple[str, dict[str, Any]]] = []
        self.owned_refs: list[Any] = []
        self.target_refs: list[Any] = []


def _principal() -> AgentPrincipal:
    return AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="publisher")


def _body(**overrides: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "service_id": "my-svc.v2",
        "agent_id": db_uuid_to_wire(GRANTEE_ID, "agent"),
        "ttl_seconds": 3600,
    }
    body.update(overrides)
    return body


def _install_stubs(
    monkeypatch: pytest.MonkeyPatch,
    recorder: _Recorder,
    *,
    raise_owned: AgentApiError | None = None,
    raise_target: AgentApiError | None = None,
) -> None:
    """Patch the shared helpers the route calls, recording each one."""

    async def set_tenant(
        session: Any, tenant_id: Any, is_platform_admin_view: bool = False
    ) -> None:
        recorder.order.append("set_tenant")
        recorder.set_tenant.append(tenant_id)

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
        recorder.order.append("audit")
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

    async def notify(session: Any, channel: str, payload: dict[str, Any]) -> None:
        recorder.notify.append((channel, payload))

    async def owned(
        session: Any,
        principal: AgentPrincipal,
        service_ref: str,
        *,
        for_update: bool = False,
    ) -> Any:
        recorder.owned_refs.append(service_ref)
        if raise_owned is not None:
            raise raise_owned
        return SimpleNamespace(id=SERVICE_ID)

    async def target(
        session: Any, principal: AgentPrincipal, agent_ref: object
    ) -> Any:
        recorder.target_refs.append(agent_ref)
        if raise_target is not None:
            raise raise_target
        return SimpleNamespace(id=GRANTEE_ID, status="active")

    monkeypatch.setattr(agent_grants, "set_tenant_context", set_tenant, raising=False)
    monkeypatch.setattr(agent_grants, "audit_emit", audit, raising=False)
    monkeypatch.setattr(agent_grants, "notify_change", notify, raising=False)
    monkeypatch.setattr(agent_grants, "require_owned_service", owned, raising=False)
    monkeypatch.setattr(agent_grants, "require_grant_target", target, raising=False)


def _patch_write(
    monkeypatch: pytest.MonkeyPatch,
    recorder: _Recorder,
    behavior: Any,
) -> None:
    """Replace ``write_grant``; ``behavior`` returns a record or raises."""

    async def write(
        session: Any,
        *,
        tenant_id: Any,
        agent_id: Any,
        service_id: Any,
        action: str,
        constraints: dict[str, Any],
        expires_at: datetime | None,
        grantor: Any,
        now: datetime | None = None,
    ) -> Any:
        recorder.order.append("write")
        call = {
            "tenant_id": tenant_id,
            "agent_id": agent_id,
            "service_id": service_id,
            "action": action,
            "constraints": constraints,
            "expires_at": expires_at,
            "grantor": grantor,
            "now": now,
        }
        recorder.write.append(call)
        result = behavior(call) if callable(behavior) else behavior
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(agent_grants, "write_grant", write, raising=False)


def _record_from_call(call: dict[str, Any]) -> GrantRecord:
    grantor = call["grantor"]
    return GrantRecord(
        id=str(PERM_ID),
        wire_id=db_uuid_to_wire(PERM_ID, "perm"),
        agent_id=str(call["agent_id"]),
        service_id=str(call["service_id"]),
        action=call["action"],
        constraints=call["constraints"],
        expires_at=call["expires_at"],
        grantor_type=grantor.type,
        grantor_id=grantor.id,
        created_at=call["now"],
        created=True,
    )


def _client(session: Any, principal: AgentPrincipal) -> AsyncClient:
    """A small app that calls the create handler directly, under its path."""

    app = FastAPI()
    app.add_exception_handler(AgentApiError, agent_api_error_handler)

    @app.post("/v1/agent/grants")
    async def _create(request: Request) -> Any:
        return await agent_grants.create_agent_grant(request, principal, session)

    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    )


def _grant_statements(session: _PlainSession) -> list[tuple[str, dict[str, Any]]]:
    return [
        (sql, params)
        for sql, params in session.statements
        if "permission_grants" in sql.lower()
    ]


def _inserts(session: _GrantSession) -> list[dict[str, Any]]:
    return list(session.inserts)


# ---------------------------------------------------------------------------
# C-afe1faca — a grant is created
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-afe1faca")
@pytest.mark.asyncio
async def test_C_afe1faca_a_grant_is_created(monkeypatch: pytest.MonkeyPatch) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post(
            "/v1/agent/grants", json=_body(constraints=RATE_LIMIT)
        )

    assert response.status_code == 201, response.text
    body = response.json()

    assert len(recorder.write) == 1, "write_grant did not run exactly once"
    call = recorder.write[0]
    assert str(call["tenant_id"]) == str(TENANT_ID)
    assert str(call["agent_id"]) == str(GRANTEE_ID)
    assert str(call["service_id"]) == str(SERVICE_ID)
    assert call["action"] == "call"
    assert call["constraints"] == RATE_LIMIT
    assert call["grantor"].type == "agent"
    assert str(call["grantor"].id) == str(AGENT_ID)
    assert call["now"] is not None, "write_grant was not given the route's now"
    assert call["expires_at"] == call["now"] + timedelta(seconds=3600)

    assert recorder.set_tenant == [TENANT_ID]
    assert "set_tenant" in recorder.order and "write" in recorder.order
    assert recorder.order.index("set_tenant") < recorder.order.index("write")

    assert len(recorder.audit) == 1, "the create did not write exactly one event"
    event = recorder.audit[0]
    assert event["event_type"] == "agent.permission.granted"
    assert str(event["actor_id"]) == str(AGENT_ID)
    assert event["actor_type"] == "agent"
    assert event["target_type"] == "permission"
    assert str(event["target_id"]) == str(PERM_ID)
    assert event["payload"]["grantor_type"] == "agent"
    assert event["payload"]["grantor_id"] == db_uuid_to_wire(AGENT_ID, "agent")
    assert event["payload"]["agent_id"] == db_uuid_to_wire(GRANTEE_ID, "agent")
    assert event["payload"]["service_id"] == db_uuid_to_wire(SERVICE_ID, "svc")

    assert set(body) == VIEW_KEYS
    assert body["id"] == db_uuid_to_wire(PERM_ID, "perm")
    assert body["service_id"] == db_uuid_to_wire(SERVICE_ID, "svc")
    assert body["agent_id"] == db_uuid_to_wire(GRANTEE_ID, "agent")
    assert body["action"] == "call"
    assert body["constraints"] == RATE_LIMIT
    assert body["expires_at"] == call["expires_at"].isoformat()
    assert body["expired"] is False
    assert body["grantor_type"] == "agent"
    assert body["grantor_id"] == db_uuid_to_wire(AGENT_ID, "agent")


@pytest.mark.l4("C-afe1faca")
@pytest.mark.asyncio
async def test_C_afe1faca_default_action_and_optional_constraints(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == 201, response.text
    call = recorder.write[0]
    assert call["action"] == "call"
    assert call["constraints"] == {}
    assert response.json()["constraints"] == {}


# ---------------------------------------------------------------------------
# C-c5287d49 — the cap
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-c5287d49")
@pytest.mark.asyncio
async def test_C_c5287d49_the_cap_accepts_equal_and_refuses_one_more(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(CAP_ENV, "3600")

    accepted = _Recorder()
    _install_stubs(monkeypatch, accepted)
    accepted_session = _GrantSession()
    async with _client(accepted_session, _principal()) as client:
        response = await client.post(
            "/v1/agent/grants", json=_body(ttl_seconds=3600)
        )
    assert response.status_code == 201, response.text
    assert len(_inserts(accepted_session)) == 1
    assert len(accepted.audit) == 1

    refused = _Recorder()
    _install_stubs(monkeypatch, refused)
    refused_session = _GrantSession()
    async with _client(refused_session, _principal()) as client:
        response = await client.post(
            "/v1/agent/grants", json=_body(ttl_seconds=3601)
        )
    assert response.status_code == 422, response.text
    assert response.json() == {
        "code": "mintkey:invalid_expires_at",
        "title": "Invalid expires_at",
        "reason": "expires_at_too_far",
        "max_ttl_seconds": 3600,
    }
    assert _inserts(refused_session) == []
    assert refused.audit == []


# ---------------------------------------------------------------------------
# C-57dcb6d1 — an identical grant and a conflict
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-57dcb6d1")
@pytest.mark.asyncio
async def test_C_57dcb6d1_identical_grant_answers_200_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    record = GrantRecord(
        id=str(PERM_ID),
        wire_id=db_uuid_to_wire(PERM_ID, "perm"),
        agent_id=str(GRANTEE_ID),
        service_id=str(SERVICE_ID),
        action="call",
        constraints={},
        expires_at=None,
        grantor_type="agent",
        grantor_id=str(AGENT_ID),
        created_at=NOW,
        created=False,
    )
    _patch_write(monkeypatch, recorder, record)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == 200, response.text
    assert len(recorder.write) == 1, "the handler did not reach write_grant"
    body = response.json()
    assert set(body) == VIEW_KEYS
    assert body["id"] == db_uuid_to_wire(PERM_ID, "perm")
    assert body["service_id"] == db_uuid_to_wire(SERVICE_ID, "svc")
    assert body["agent_id"] == db_uuid_to_wire(GRANTEE_ID, "agent")
    assert body["constraints"] == {}
    assert body["expires_at"] is None
    assert body["expired"] is False
    assert body["grantor_type"] == "agent"
    assert body["grantor_id"] == db_uuid_to_wire(AGENT_ID, "agent")
    assert body["created_at"] == NOW.isoformat()
    assert recorder.audit == []


@pytest.mark.l4("C-57dcb6d1")
@pytest.mark.asyncio
async def test_C_57dcb6d1_conflict_answers_409_and_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    _patch_write(monkeypatch, recorder, GrantConflict("other expiry"))
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == 409, response.text
    assert len(recorder.write) == 1, "the handler did not reach write_grant"
    body = response.json()
    assert body["code"] == "mintkey:grant_conflict"
    assert body["title"] == "Grant conflict"
    assert isinstance(body.get("hint"), str) and body["hint"]
    assert recorder.audit == []


# ---------------------------------------------------------------------------
# C-35549a2d — a live grant with another expiry, through the real write path
# ---------------------------------------------------------------------------


def _live_row(expires_at: datetime) -> Any:
    return SimpleNamespace(
        id=str(PERM_ID),
        tenant_id=str(TENANT_ID),
        agent_id=str(GRANTEE_ID),
        service_id=str(SERVICE_ID),
        action="call",
        constraints="{}",
        expires_at=expires_at,
        grantor_type="agent",
        grantor_id=str(AGENT_ID),
        created_at=NOW,
    )


@pytest.mark.l4("C-35549a2d")
@pytest.mark.asyncio
async def test_C_35549a2d_live_row_conflicts_then_no_row_creates(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(CAP_ENV, "86400")
    requested = datetime.now(timezone.utc) + timedelta(hours=1)
    existing = requested + timedelta(hours=1)

    conflict_recorder = _Recorder()
    _install_stubs(monkeypatch, conflict_recorder)
    conflict_session = _GrantSession(_live_row(existing))
    async with _client(conflict_session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == 409, response.text
    assert response.json()["code"] == "mintkey:grant_conflict"
    assert _inserts(conflict_session) == []
    assert conflict_recorder.audit == []
    assert conflict_session.statements, "the write path ran no statement"
    assert "pg_advisory_xact_lock" in conflict_session.statements[0][0].lower()

    created_recorder = _Recorder()
    _install_stubs(monkeypatch, created_recorder)
    created_session = _GrantSession()
    async with _client(created_session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == 201, response.text
    assert len(_inserts(created_session)) == 1
    assert len(created_recorder.audit) == 1
    assert created_session.statements, "the write path ran no statement"
    assert "pg_advisory_xact_lock" in created_session.statements[0][0].lower()


# ---------------------------------------------------------------------------
# C-7d6696f9 — not the owner
# ---------------------------------------------------------------------------


NOT_OWNER = AgentApiError(
    403, {"code": "mintkey:not_owner", "title": "Not the owner of this service"}
)
SERVICE_NOT_FOUND = AgentApiError(
    404, {"code": "mintkey:not_found", "title": "Service not found"}
)


@pytest.mark.l4("C-7d6696f9")
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("refusal", "status"),
    [
        pytest.param(NOT_OWNER, 403, id="other_agent"),
        pytest.param(NOT_OWNER, 403, id="operator_owned"),
        pytest.param(SERVICE_NOT_FOUND, 404, id="other_tenant"),
        pytest.param(SERVICE_NOT_FOUND, 404, id="unknown_slug"),
        pytest.param(NOT_OWNER, 403, id="grant_only"),
    ],
)
async def test_C_7d6696f9_not_the_owner_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
    refusal: AgentApiError,
    status: int,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder, raise_owned=refusal)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == status, response.text
    body = response.json()
    assert body["code"] == refusal.body["code"]
    assert body["title"] == refusal.body["title"]
    assert recorder.write == []
    assert recorder.audit == []
    assert _grant_statements(session) == []


# ---------------------------------------------------------------------------
# C-1f75471b — refused bodies
# ---------------------------------------------------------------------------


REFUSED_BODIES = [
    pytest.param(_body(ttl_seconds=59), "ttl_seconds", id="ttl_below_min"),
    pytest.param(_body(ttl_seconds=7_776_001), "ttl_seconds", id="ttl_above_max"),
    pytest.param(_body(ttl_seconds="3600"), "ttl_seconds", id="ttl_text"),
    pytest.param(_body(ttl_seconds=True), "ttl_seconds", id="ttl_boolean"),
    pytest.param(_body(action="a b"), "action", id="bad_action"),
    pytest.param(
        _body(constraints={"unknown": {}}), "constraints", id="unknown_constraint"
    ),
    pytest.param(_body(granted_by="agent_x"), None, id="extra_granted_by"),
    pytest.param(_body(tenant_id=str(TENANT_ID)), None, id="extra_tenant_id"),
]


@pytest.mark.l4("C-1f75471b")
@pytest.mark.asyncio
@pytest.mark.parametrize(("body", "field"), REFUSED_BODIES)
async def test_C_1f75471b_refused_body_answers_one_validation_body(
    monkeypatch: pytest.MonkeyPatch,
    body: dict[str, Any],
    field: str | None,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=body)

    assert response.status_code == 422, response.text
    assert response.json() == {
        "code": "mintkey:validation_failed",
        "title": "Invalid request body",
        "field": field,
    }
    assert "granted_by" not in response.text
    assert "a b" not in response.text
    assert recorder.write == []
    assert recorder.audit == []
    assert _grant_statements(session) == []


@pytest.mark.l4("C-1f75471b")
@pytest.mark.asyncio
async def test_C_1f75471b_missing_agent_id_is_a_refused_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()
    body = _body()
    del body["agent_id"]

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=body)

    assert response.status_code == 422, response.text
    assert response.json() == {
        "code": "mintkey:validation_failed",
        "title": "Invalid request body",
        "field": "agent_id",
    }
    assert recorder.write == []
    assert recorder.audit == []
    assert _grant_statements(session) == []


# ---------------------------------------------------------------------------
# C-1f75471b — refused grantees
# ---------------------------------------------------------------------------


INVALID_TARGET = {
    "self": AgentApiError(
        422,
        {
            "code": "mintkey:invalid_target",
            "title": "Invalid grantee",
            "reason": "self",
        },
    ),
    "agent_not_active": AgentApiError(
        422,
        {
            "code": "mintkey:invalid_target",
            "title": "Invalid grantee",
            "reason": "agent_not_active",
        },
    ),
    "other_tenant": AgentApiError(
        404, {"code": "mintkey:not_found", "title": "Agent not found"}
    ),
    "invalid_id": AgentApiError(
        422,
        {
            "code": "mintkey:invalid_target",
            "title": "Invalid grantee",
            "reason": "invalid_id",
        },
    ),
}


@pytest.mark.l4("C-1f75471b")
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("refusal", "status"),
    [
        pytest.param(INVALID_TARGET["self"], 422, id="self"),
        pytest.param(INVALID_TARGET["agent_not_active"], 422, id="revoked_agent"),
        pytest.param(INVALID_TARGET["other_tenant"], 404, id="other_tenant"),
        pytest.param(INVALID_TARGET["invalid_id"], 422, id="agent_xyz"),
    ],
)
async def test_C_1f75471b_refused_grantee_writes_nothing(
    monkeypatch: pytest.MonkeyPatch,
    refusal: AgentApiError,
    status: int,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder, raise_target=refusal)
    _patch_write(monkeypatch, recorder, _record_from_call)
    session = _PlainSession()

    async with _client(session, _principal()) as client:
        response = await client.post("/v1/agent/grants", json=_body())

    assert response.status_code == status, response.text
    assert response.json() == refusal.body
    assert recorder.write == []
    assert recorder.audit == []
    assert _grant_statements(session) == []
