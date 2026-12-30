"""Unit tests: an owner revokes a grant and lists the live grants of a service.

Task 2.2 of agent-granted-access. The scenarios of "An owner revokes any grant
of its service" and "An owner lists the live grants of its service" decide:

  1. the owner revokes a grant an operator gave and one it gave itself: 200
     ``{"id": <perm wire id>, "revoked": true}`` after ``set_tenant_context``
     ran with the principal's tenant; ``delete_grant`` ran once with the DB id
     of the grant; each event names the caller as ``revoked_by`` and the
     original grantor; each NOTIFY payload has ``event``
     ``agent.permission.revoked``, ``service_id`` and ``revoked_at``;
  2. a grant on another agent's service or on an operator-owned service is
     403, a grant id with no row and a ``delete_grant`` returning None are
     404 ``Grant not found``, ``perm_xyz`` is 422 ``Invalid id`` with field
     ``grant_id``; ``delete_grant`` runs only for the None case, and no event
     and no NOTIFY are written in any of them;
  3. the owner's list answers two views with ``agent_name``, the tenant
     context ran first, the SELECT carries the live-grant condition and is
     pinned to the tenant and the service's DB id;
  4. a list for another agent's service or an operator-owned service is 403,
     an unknown slug is 404, a missing ``service_id`` is the 422 validation
     body, and no grant SELECT ran in any of them.

The handlers are called directly from a small test app (the production router
is not part of this task); the route's own SELECT is answered by the fake
session, the shared helpers are patched at ``admin_api.api.agent_grants``.

Sources:
  - `openspec/changes/agent-granted-access/spec.md` — An owner revokes any
    grant of its service; An owner lists the live grants of its service
  - `openspec/changes/agent-granted-access/design.md` — D2, D4, D8, D10, D12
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
from admin_api.services.grants import GrantRecord
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-0000000000a1")
GRANTEE_ID = UUID("00000000-0000-0000-0000-0000000000a2")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000b1")
PERM2_ID = UUID("00000000-0000-0000-0000-0000000000b2")
OPERATOR_ID = UUID("00000000-0000-0000-0000-0000000000c1")

NOW = datetime(2026, 11, 25, 12, 0, tzinfo=timezone.utc)
LATER = datetime.now(timezone.utc) + timedelta(days=30)

PERM_WIRE = db_uuid_to_wire(PERM_ID, "perm")
PERM2_WIRE = db_uuid_to_wire(PERM2_ID, "perm")
SVC_WIRE = db_uuid_to_wire(SERVICE_ID, "svc")
AGENT_WIRE = db_uuid_to_wire(GRANTEE_ID, "agent")
CALLER_WIRE = db_uuid_to_wire(AGENT_ID, "agent")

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
    """The slice of a SQLAlchemy result the handlers use."""

    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows

    def fetchone(self) -> Any | None:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[Any]:
        return list(self._rows)


class _RecordingSession:
    """A fake session that records statements and answers as configured."""

    def __init__(self, rows: list[Any]) -> None:
        self._rows = rows
        self.statements: list[tuple[str, dict[str, Any]]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> _Result:
        sql = " ".join(str(statement).split())
        self.statements.append((sql, dict(params or {})))
        if "permission_grants" in sql.lower():
            return _Result(self._rows)
        return _Result([])

    async def commit(self) -> None:
        return None

    def grant_statements(self) -> list[tuple[str, dict[str, Any]]]:
        return [
            (sql, params)
            for sql, params in self.statements
            if "permission_grants" in sql.lower()
        ]


class _Recorder:
    """The calls the route makes to the shared helpers, in order."""

    def __init__(self) -> None:
        self.order: list[str] = []
        self.set_tenant: list[Any] = []
        self.audit: list[dict[str, Any]] = []
        self.notify: list[tuple[str, dict[str, Any]]] = []
        self.owned_refs: list[Any] = []
        self.delete_calls: list[dict[str, Any]] = []


def _principal() -> AgentPrincipal:
    return AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="publisher")


def _install_stubs(
    monkeypatch: pytest.MonkeyPatch,
    recorder: _Recorder,
    *,
    raise_owned: AgentApiError | None = None,
    revoked: GrantRecord | None = None,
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
        recorder.order.append("notify")
        recorder.notify.append((channel, payload))

    async def owned(
        session: Any,
        principal: AgentPrincipal,
        service_ref: str,
        *,
        for_update: bool = False,
    ) -> Any:
        recorder.order.append("owned")
        recorder.owned_refs.append(service_ref)
        if raise_owned is not None:
            raise raise_owned
        return SimpleNamespace(id=SERVICE_ID)

    async def delete(
        session: Any,
        *,
        tenant_id: Any,
        grant_id: Any,
        agent_id: Any = None,
    ) -> Any:
        recorder.order.append("delete")
        recorder.delete_calls.append(
            {"tenant_id": tenant_id, "grant_id": grant_id, "agent_id": agent_id}
        )
        return revoked

    monkeypatch.setattr(agent_grants, "set_tenant_context", set_tenant, raising=False)
    monkeypatch.setattr(agent_grants, "audit_emit", audit, raising=False)
    monkeypatch.setattr(agent_grants, "notify_change", notify, raising=False)
    monkeypatch.setattr(agent_grants, "require_owned_service", owned, raising=False)
    monkeypatch.setattr(agent_grants, "delete_grant", delete, raising=False)


def _revoked_record(grantor_type: str, grantor_id: str | None) -> GrantRecord:
    """A deleted grant as ``delete_grant`` would return it."""
    return GrantRecord(
        id=str(PERM_ID),
        wire_id=PERM_WIRE,
        agent_id=str(GRANTEE_ID),
        service_id=str(SERVICE_ID),
        action="call",
        constraints={},
        expires_at=None,
        grantor_type=grantor_type,
        grantor_id=grantor_id,
        created_at=NOW,
        created=False,
    )


def _revoke_client(session: Any, principal: AgentPrincipal) -> AsyncClient:
    """A small app that calls the revoke handler directly, under its path."""

    app = FastAPI()
    app.add_exception_handler(AgentApiError, agent_api_error_handler)

    @app.post("/v1/agent/grants/{grant_id}/revoke")
    async def _revoke(grant_id: str, request: Request) -> Any:
        return await agent_grants.revoke_agent_grant(
            grant_id, request, principal, session
        )

    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    )


def _list_client(session: Any, principal: AgentPrincipal) -> AsyncClient:
    """A small app that calls the list handler directly, under its path."""

    app = FastAPI()
    app.add_exception_handler(AgentApiError, agent_api_error_handler)

    @app.get("/v1/agent/grants")
    async def _list(request: Request) -> Any:
        return await agent_grants.list_agent_grants(request, principal, session)

    return AsyncClient(
        transport=ASGITransport(app=app, raise_app_exceptions=False),
        base_url="http://test",
    )


# ---------------------------------------------------------------------------
# C-35dc2629 — an owner revokes a grant
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-35dc2629")
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("grantor_type", "grantor_id", "case"),
    [
        pytest.param("operator", str(OPERATOR_ID), "operator_granted", id="operator_granted"),
        pytest.param("agent", str(AGENT_ID), "self_granted", id="self_granted"),
    ],
)
async def test_C_35dc2629_owner_revokes_a_grant(
    monkeypatch: pytest.MonkeyPatch,
    grantor_type: str,
    grantor_id: str,
    case: str,
) -> None:
    recorder = _Recorder()
    _install_stubs(
        monkeypatch, recorder, revoked=_revoked_record(grantor_type, grantor_id)
    )
    session = _RecordingSession([SimpleNamespace(service_id=str(SERVICE_ID))])

    async with _revoke_client(session, _principal()) as client:
        response = await client.post(f"/v1/agent/grants/{PERM_WIRE}/revoke")

    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body, dict), "the revoke did not answer an object"
    assert body == {"id": PERM_WIRE, "revoked": True}

    assert recorder.set_tenant == [TENANT_ID]
    assert recorder.order, "the route ran none of the recorded helpers"
    assert recorder.order[0] == "set_tenant"

    assert len(recorder.delete_calls) == 1, "delete_grant did not run exactly once"
    call = recorder.delete_calls[0]
    assert str(call["tenant_id"]) == str(TENANT_ID)
    assert call["grant_id"] == str(PERM_ID)
    assert call["agent_id"] is None

    assert recorder.owned_refs == [SVC_WIRE], "the service was not resolved by svc id"

    assert len(recorder.audit) == 1, "the revoke did not write exactly one event"
    event = recorder.audit[0]
    assert event["event_type"] == "agent.permission.revoked"
    assert str(event["actor_id"]) == str(AGENT_ID)
    assert event["actor_type"] == "agent"
    assert event["target_type"] == "permission"
    assert str(event["target_id"]) == str(PERM_ID)
    assert event["payload"]["revoked_by_id"] == CALLER_WIRE
    assert event["payload"]["grantor_type"] == grantor_type
    if grantor_type == "agent":
        assert event["payload"]["grantor_id"] == db_uuid_to_wire(grantor_id, "agent")
    else:
        assert event["payload"]["grantor_id"] == grantor_id

    assert len(recorder.notify) == 1, "the revoke did not publish exactly one NOTIFY"
    channel, payload = recorder.notify[0]
    assert channel == "mintkey:agent"
    assert payload["event"] == "agent.permission.revoked"
    assert payload["service_id"] == SVC_WIRE
    assert isinstance(payload["revoked_at"], str) and payload["revoked_at"]


# ---------------------------------------------------------------------------
# C-c691951c — not the owner, no grant, bad id
# ---------------------------------------------------------------------------


NOT_OWNER = AgentApiError(
    403, {"code": "mintkey:not_owner", "title": "Not the owner of this service"}
)
SERVICE_NOT_FOUND = AgentApiError(
    404, {"code": "mintkey:not_found", "title": "Service not found"}
)

_REVOKED = _revoked_record("operator", str(OPERATOR_ID))


@pytest.mark.l4("C-c691951c")
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("case", "rows", "refusal", "status", "delete_runs"),
    [
        pytest.param(
            "other_agents_service",
            [SimpleNamespace(service_id=str(SERVICE_ID))],
            NOT_OWNER,
            403,
            False,
            id="other_agents_service",
        ),
        pytest.param(
            "operator_owned_service",
            [SimpleNamespace(service_id=str(SERVICE_ID))],
            NOT_OWNER,
            403,
            False,
            id="operator_owned_service",
        ),
        pytest.param(
            "unknown_grant",
            [],
            None,
            404,
            False,
            id="grant_id_with_no_row",
        ),
        pytest.param(
            "delete_returns_none",
            [SimpleNamespace(service_id=str(SERVICE_ID))],
            None,
            404,
            True,
            id="delete_grant_returns_none",
        ),
        pytest.param(
            "bad_id",
            [],
            None,
            422,
            False,
            id="perm_xyz",
        ),
    ],
)
async def test_C_c691951c_revoke_refusals_write_nothing(
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    rows: list[Any],
    refusal: AgentApiError | None,
    status: int,
    delete_runs: bool,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder, raise_owned=refusal, revoked=None)
    session = _RecordingSession(rows)

    grant_id = "perm_xyz" if case == "bad_id" else PERM_WIRE
    async with _revoke_client(session, _principal()) as client:
        response = await client.post(f"/v1/agent/grants/{grant_id}/revoke")

    assert response.status_code == status, response.text
    body = response.json()
    assert isinstance(body, dict), "the refusal did not answer an object"

    if refusal is not None:
        assert body == refusal.body
    elif case == "unknown_grant" or case == "delete_returns_none":
        assert body["code"] == "mintkey:not_found"
        assert body["title"] == "Grant not found"
    else:
        assert body["code"] == "mintkey:invalid_id"
        assert body["title"] == "Invalid id"
        assert body["field"] == "grant_id"

    if delete_runs:
        assert len(recorder.delete_calls) == 1
    else:
        assert recorder.delete_calls == []
    assert recorder.audit == []
    assert recorder.notify == []


# ---------------------------------------------------------------------------
# C-dff6f10b — the owner's list
# ---------------------------------------------------------------------------


def _list_rows() -> list[Any]:
    return [
        SimpleNamespace(
            id=str(PERM_ID),
            service_id=str(SERVICE_ID),
            agent_id=str(GRANTEE_ID),
            action="call",
            constraints="{}",
            expires_at=None,
            grantor_type="operator",
            grantor_id=None,
            created_at=NOW,
            name="Grantee One",
        ),
        SimpleNamespace(
            id=str(PERM2_ID),
            service_id=str(SERVICE_ID),
            agent_id=str(GRANTEE_ID),
            action="read",
            constraints={"rate_limit": {"requests_per_second": 5}},
            expires_at=LATER,
            grantor_type="agent",
            grantor_id=str(AGENT_ID),
            created_at=NOW,
            name="Grantee Two",
        ),
    ]


@pytest.mark.l4("C-dff6f10b")
@pytest.mark.asyncio
async def test_C_dff6f10b_owner_lists_two_live_grants(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder)
    session = _RecordingSession(_list_rows())

    async with _list_client(session, _principal()) as client:
        response = await client.get(
            "/v1/agent/grants", params={"service_id": "my-svc.v2"}
        )

    assert response.status_code == 200, response.text
    body = response.json()
    assert isinstance(body, dict), "the list did not answer an object"
    assert body["service_id"] == SVC_WIRE

    grants = body["grants"]
    assert isinstance(grants, list) and len(grants) == 2, (
        f"the list did not answer exactly two views: {body}"
    )
    first, second = grants
    assert set(first) == VIEW_KEYS | {"agent_name"}
    assert set(second) == VIEW_KEYS | {"agent_name"}

    assert first["id"] == PERM_WIRE
    assert first["service_id"] == SVC_WIRE
    assert first["agent_id"] == AGENT_WIRE
    assert first["action"] == "call"
    assert first["constraints"] == {}
    assert first["agent_name"] == "Grantee One"
    assert first["expires_at"] is None
    assert first["expired"] is False
    assert first["grantor_type"] == "operator"
    assert first["grantor_id"] is None
    assert first["created_at"] == NOW.isoformat()

    assert second["id"] == PERM2_WIRE
    assert second["action"] == "read"
    assert second["constraints"] == {"rate_limit": {"requests_per_second": 5}}
    assert second["agent_name"] == "Grantee Two"
    assert second["expires_at"] == LATER.isoformat()
    assert second["expired"] is False
    assert second["grantor_type"] == "agent"
    assert second["grantor_id"] == CALLER_WIRE

    assert recorder.set_tenant == [TENANT_ID]
    assert recorder.order, "the route ran none of the recorded helpers"
    assert recorder.order[0] == "set_tenant"

    grant_selects = session.grant_statements()
    assert len(grant_selects) == 1, "the grants were not read with one SELECT"
    sql, params = grant_selects[0]
    normalized = " ".join(sql.lower().split())
    assert "expires_at is null or expires_at > now()" in normalized
    assert str(TENANT_ID) in params.values(), "the SELECT is not pinned to the tenant"
    assert str(SERVICE_ID) in params.values(), "the SELECT is not pinned to the service"


# ---------------------------------------------------------------------------
# C-1a99ee83 — not the owner, and no service
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-1a99ee83")
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("service_id", "refusal", "status"),
    [
        pytest.param("my-svc.v2", NOT_OWNER, 403, id="other_agents_service"),
        pytest.param("my-svc.v2", NOT_OWNER, 403, id="operator_owned_service"),
        pytest.param("my-svc.v2", SERVICE_NOT_FOUND, 404, id="unknown_slug"),
        pytest.param(None, None, 422, id="missing_service_id"),
    ],
)
async def test_C_1a99ee83_list_refusals_run_no_grant_select(
    monkeypatch: pytest.MonkeyPatch,
    service_id: str | None,
    refusal: AgentApiError | None,
    status: int,
) -> None:
    recorder = _Recorder()
    _install_stubs(monkeypatch, recorder, raise_owned=refusal)
    session = _RecordingSession([])

    params: dict[str, Any] = {}
    if service_id is not None:
        params["service_id"] = service_id
    async with _list_client(session, _principal()) as client:
        response = await client.get("/v1/agent/grants", params=params)

    assert response.status_code == status, response.text
    body = response.json()
    assert isinstance(body, dict), "the refusal did not answer an object"
    if refusal is not None:
        assert body == refusal.body
    else:
        assert body == {
            "code": "mintkey:validation_failed",
            "title": "Invalid request body",
            "field": "service_id",
        }

    assert session.grant_statements() == [], "a refused list read the grants"
    assert recorder.delete_calls == []
    assert recorder.audit == []
    assert recorder.notify == []
