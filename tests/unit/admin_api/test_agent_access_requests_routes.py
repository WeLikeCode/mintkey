"""Unit tests: the agent access-request routes.

Task 4.1 of agent-access-requests. The six scenarios of "The agent request
routes" other than the route-table scenario decide:

  1. any agent asks, lists and cancels;
  2. refused bodies and ids;
  3. the service filter and the create reference;
  4. publishers decide, consumers do not;
  5. the decision ttl is checked;
  6. errors keep their code.

The production router does not exist in the red step, so ``_routes_module``
fails by assertion until ``admin_api.api.agent_access_requests`` gives one.
The service functions and ``check_decision_ttl`` are patched at the route
module; the role refusal of scenario 4 uses the real
``require_publisher_principal`` with its own recording session, as
``test_agent_role_refusal.py`` does.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md`
    — The agent request routes
  - `openspec/changes/agent-access-requests/design.md` — D1, D3, D4, D5, D6
"""

# ruff: noqa: E402 — the service packages are imported after sys.path setup.
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.auth import agent_principal
from admin_api.auth.agent_principal import (
    AgentApiError,
    AgentPrincipal,
    agent_api_error_handler,
    require_agent_principal,
)
from admin_api.db.deps import get_db_session
from admin_api.services.access_requests import AccessRequestError
from admin_api.services.grants import Grantor
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-000000000022")
REQUEST_ID = UUID("00000000-0000-0000-0000-0000000000b1")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")

REQUEST_WIRE = db_uuid_to_wire(REQUEST_ID, "areq")
SERVICE_WIRE = db_uuid_to_wire(SERVICE_ID, "svc")

CONSUMER = AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="consumer")
PUBLISHER = AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="publisher")

PENDING_VIEW = {"id": REQUEST_WIRE, "status": "pending"}
CANCELLED_VIEW = {"id": REQUEST_WIRE, "status": "cancelled"}
APPROVED_VIEW = {
    "id": REQUEST_WIRE,
    "status": "approved",
    "grant": {"id": "perm_x", "action": "call", "expires_at": "2026-12-03T13:00:00+00:00"},
}
DENIED_VIEW = {"id": REQUEST_WIRE, "status": "denied"}


# ---------------------------------------------------------------------------
# Fakes and helpers
# ---------------------------------------------------------------------------


def _routes_module() -> Any:
    """Return the route module; fail by assertion while it does not exist."""
    try:
        module = importlib.import_module(
            "admin_api.api.agent_access_requests"
        )
    except ModuleNotFoundError:
        module = None
    assert module is not None, (
        "admin_api.api.agent_access_requests is missing"
    )
    router = getattr(module, "router", None)
    assert router is not None, (
        "admin_api.api.agent_access_requests.router is missing"
    )
    return module


class _Calls:
    """The calls the route makes to ``set_tenant_context`` and the rules."""

    def __init__(self) -> None:
        self.events: list[str] = []
        self.tenants: list[Any] = []
        self.kwargs: dict[str, list[dict[str, Any]]] = {}

    def of(self, name: str) -> list[dict[str, Any]]:
        return self.kwargs.get(name, [])


def _unexpected(**kwargs: Any) -> Any:
    raise AssertionError(f"unexpected service call: {kwargs}")


def _outcome(handler: Any, kwargs: dict[str, Any]) -> Any:
    """Run a handler: an exception is raised, a value is returned."""
    if isinstance(handler, BaseException):
        raise handler
    if handler is None:
        raise AssertionError(f"unexpected service call: {kwargs}")
    return handler(**kwargs)


def _patch_routes(
    monkeypatch: pytest.MonkeyPatch,
    module: Any,
    calls: _Calls,
    *,
    create: Any = None,
    list_: Any = None,
    cancel: Any = None,
    decide: Any = None,
    check_ttl: Any = None,
) -> None:
    """Patch the shared helpers the route calls, recording each one."""

    async def set_tenant(
        session: Any, tenant_id: Any, is_platform_admin_view: bool = False
    ) -> None:
        calls.events.append("tenant")
        calls.tenants.append(tenant_id)

    monkeypatch.setattr(
        module, "set_tenant_context", set_tenant, raising=False
    )

    def install(name: str, handler: Any) -> None:
        async def fake(*args: Any, **kwargs: Any) -> Any:
            calls.events.append(name)
            calls.kwargs.setdefault(name, []).append(kwargs)
            return _outcome(handler, kwargs)

        monkeypatch.setattr(module, name, fake, raising=False)

    install("create_access_request", create)
    install("list_access_requests", list_)
    install("cancel_access_request", cancel)
    install("decide_access_request", decide)
    if check_ttl is not None:
        monkeypatch.setattr(module, "check_decision_ttl", check_ttl, raising=False)


def _make_app(module: Any, principal: AgentPrincipal) -> FastAPI:
    """A test app with the route module and the principal overridden."""

    app = FastAPI()
    app.add_exception_handler(AgentApiError, agent_api_error_handler)
    app.include_router(module.router, prefix="/v1/agent")

    async def _principal() -> AgentPrincipal:
        return principal

    app.dependency_overrides[require_agent_principal] = _principal

    async def _session() -> Any:
        yield SimpleNamespace()

    app.dependency_overrides[get_db_session] = _session
    return app


async def _request(
    app: FastAPI, method: str, path: str, **kwargs: Any
) -> Any:
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(
        transport=transport, base_url="http://test"
    ) as client:
        return await client.request(method, path, **kwargs)


def _assert_tenant_before_each_service(calls: _Calls) -> None:
    """Every service call is preceded by its own ``set_tenant_context``."""
    seen_tenant = False
    for event in calls.events:
        if event == "tenant":
            seen_tenant = True
            continue
        assert seen_tenant, f"{event} ran before set_tenant_context"
        seen_tenant = False
    assert all(tenant == TENANT_ID for tenant in calls.tenants), calls.tenants


def _spec_ttl(value: object) -> int | None:
    """A stand-in for ``check_decision_ttl`` with the documented answers."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise AccessRequestError(
            422,
            "invalid_ttl",
            "Invalid ttl_seconds",
            reason="ttl_not_integer",
        )
    if not 60 <= value <= 7_776_000:
        raise AccessRequestError(
            422,
            "invalid_ttl",
            "Invalid ttl_seconds",
            reason="ttl_out_of_range",
        )
    return value


# ---------------------------------------------------------------------------
# C-2a10a363 — any agent asks, lists and cancels
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-2a10a363")
async def test_C_2a10a363_any_agent_asks_lists_and_cancels(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    _patch_routes(
        monkeypatch,
        module,
        calls,
        create=lambda **kwargs: PENDING_VIEW,
        list_=lambda **kwargs: [PENDING_VIEW],
        cancel=lambda **kwargs: CANCELLED_VIEW,
    )
    app = _make_app(module, CONSUMER)

    created = await _request(
        app,
        "POST",
        "/v1/agent/access-requests",
        json={"service_id": "payments", "ttl_seconds": 3600},
    )
    assert created.status_code == 201, created.text
    assert created.json() == PENDING_VIEW

    pending = await _request(
        app, "GET", "/v1/agent/access-requests?status=pending"
    )
    assert pending.status_code == 200, pending.text
    assert pending.json() == {"access_requests": [PENDING_VIEW]}

    everything = await _request(
        app, "GET", "/v1/agent/access-requests?status=all"
    )
    assert everything.status_code == 200, everything.text
    assert everything.json() == {"access_requests": [PENDING_VIEW]}

    cancelled = await _request(
        app,
        "POST",
        f"/v1/agent/access-requests/{REQUEST_WIRE}/cancel",
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json() == CANCELLED_VIEW

    weird = await _request(
        app, "GET", "/v1/agent/access-requests?status=weird"
    )
    assert weird.status_code == 422, weird.text
    assert weird.json()["code"] == "mintkey:validation_failed"
    assert weird.json()["title"] == "Invalid request body"
    assert "weird" not in weird.text

    creates = calls.of("create_access_request")
    assert len(creates) == 1
    assert creates[0]["tenant_id"] == TENANT_ID
    assert creates[0]["requester_agent_id"] == str(AGENT_ID)
    assert creates[0]["service_ref"] == "payments"
    assert creates[0]["ttl_seconds"] == 3600

    lists = calls.of("list_access_requests")
    assert len(lists) == 2
    assert lists[0]["tenant_id"] == TENANT_ID
    assert lists[0]["requester_agent_id"] == str(AGENT_ID)
    assert lists[0]["status"] == "pending"
    assert lists[1]["requester_agent_id"] == str(AGENT_ID)
    assert lists[1].get("status") is None

    cancels = calls.of("cancel_access_request")
    assert len(cancels) == 1
    assert cancels[0]["tenant_id"] == TENANT_ID
    assert cancels[0]["requester_agent_id"] == str(AGENT_ID)
    assert cancels[0]["request_id"] == str(REQUEST_ID)

    _assert_tenant_before_each_service(calls)


# ---------------------------------------------------------------------------
# C-61c1bf98 — refused bodies and ids
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-61c1bf98")
async def test_C_61c1bf98_refused_bodies_and_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    _patch_routes(
        monkeypatch,
        module,
        calls,
        create=_unexpected,
        cancel=_unexpected,
    )
    app = _make_app(module, CONSUMER)

    bodies: list[dict[str, Any]] = [
        {"service_id": "payments", "ttl_seconds": 59},
        {"service_id": "payments", "ttl_seconds": "3600"},
        {"service_id": "payments", "ttl_seconds": 7776001},
        {
            "service_id": "payments",
            "ttl_seconds": 3600,
            "reason": "x" * 501,
        },
        {"service_id": "payments", "ttl_seconds": 3600, "reason": 7},
        {
            "service_id": "payments",
            "ttl_seconds": 3600,
            "agent_id": "agent_not_allowed",
        },
        {"ttl_seconds": 3600},
    ]
    for body in bodies:
        response = await _request(
            app, "POST", "/v1/agent/access-requests", json=body
        )
        assert response.status_code == 422, (body, response.text)
        assert response.json()["code"] == "mintkey:validation_failed"
        assert response.json()["title"] == "Invalid request body"
        assert "agent_id" not in response.text, (body, response.text)

    bad_id = await _request(
        app,
        "POST",
        "/v1/agent/access-requests/areq_xyz/cancel",
    )
    assert bad_id.status_code == 422, bad_id.text
    assert bad_id.json()["code"] == "mintkey:invalid_id"
    assert bad_id.json()["title"] == "Invalid id"

    assert calls.of("create_access_request") == []
    assert calls.of("cancel_access_request") == []


# ---------------------------------------------------------------------------
# C-57bef46c — the service filter and the create reference
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-57bef46c")
async def test_C_57bef46c_the_incoming_service_filter(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    state = {"raise_invalid": False}

    def list_requests(**kwargs: Any) -> list[dict[str, Any]]:
        if state["raise_invalid"]:
            raise AccessRequestError(
                422, "invalid_id", "Invalid id", field="service_id"
            )
        return [PENDING_VIEW]

    _patch_routes(
        monkeypatch, module, calls, list_=list_requests
    )
    app = _make_app(module, PUBLISHER)

    slug = await _request(
        app,
        "GET",
        "/v1/agent/incoming-access-requests?service_id=payments",
    )
    assert slug.status_code == 200, slug.text
    assert slug.json() == {"access_requests": [PENDING_VIEW]}

    wire = await _request(
        app,
        "GET",
        f"/v1/agent/incoming-access-requests?service_id={SERVICE_WIRE}",
    )
    assert wire.status_code == 200, wire.text
    assert wire.json() == {"access_requests": [PENDING_VIEW]}

    lists = calls.of("list_access_requests")
    assert len(lists) == 2
    assert lists[0]["owner_agent_id"] == str(AGENT_ID)
    assert lists[0]["service_ref"] == "payments"
    assert lists[1]["owner_agent_id"] == str(AGENT_ID)
    assert lists[1]["service_ref"] == SERVICE_WIRE

    state["raise_invalid"] = True
    undecodable = await _request(
        app,
        "GET",
        "/v1/agent/incoming-access-requests?service_id=svc_xyz",
    )
    assert undecodable.status_code == 422, undecodable.text
    assert undecodable.json()["code"] == "mintkey:invalid_id"
    assert undecodable.json()["title"] == "Invalid id"
    assert undecodable.json()["field"] == "service_id"

    called = len(calls.of("list_access_requests"))
    for bad in ("a/b", ".."):
        response = await _request(
            app,
            "GET",
            f"/v1/agent/incoming-access-requests?service_id={bad}",
        )
        assert response.status_code == 422, (bad, response.text)
        assert response.json()["code"] == "mintkey:validation_failed"
        assert response.json()["title"] == "Invalid request body"
    assert len(calls.of("list_access_requests")) == called


@pytest.mark.asyncio
@pytest.mark.l4("C-57bef46c")
async def test_C_57bef46c_the_create_service_reference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    _patch_routes(
        monkeypatch,
        module,
        calls,
        create=lambda **kwargs: PENDING_VIEW,
    )
    app = _make_app(module, CONSUMER)

    created = await _request(
        app,
        "POST",
        "/v1/agent/access-requests",
        json={"service_id": "payments", "ttl_seconds": 3600},
    )
    assert created.status_code == 201, created.text
    assert created.json() == PENDING_VIEW

    creates = calls.of("create_access_request")
    assert len(creates) == 1
    assert creates[0]["service_ref"] == "payments"

    refused = await _request(
        app,
        "POST",
        "/v1/agent/access-requests",
        json={"service_id": "a/b", "ttl_seconds": 3600},
    )
    assert refused.status_code == 422, refused.text
    assert refused.json()["code"] == "mintkey:validation_failed"
    assert len(calls.of("create_access_request")) == 1


# ---------------------------------------------------------------------------
# C-1de391e7 — publishers decide, consumers do not
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-1de391e7")
async def test_C_1de391e7_publishers_list_and_decide(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()

    def decide(**kwargs: Any) -> dict[str, Any]:
        if kwargs["decision"] == "approve":
            return APPROVED_VIEW
        return DENIED_VIEW

    _patch_routes(
        monkeypatch,
        module,
        calls,
        list_=lambda **kwargs: [PENDING_VIEW],
        decide=decide,
        check_ttl=_spec_ttl,
    )
    app = _make_app(module, PUBLISHER)

    pending = await _request(
        app, "GET", "/v1/agent/incoming-access-requests"
    )
    assert pending.status_code == 200, pending.text
    assert pending.json() == {"access_requests": [PENDING_VIEW]}

    everything = await _request(
        app, "GET", "/v1/agent/incoming-access-requests?status=all"
    )
    assert everything.status_code == 200, everything.text
    assert everything.json() == {"access_requests": [PENDING_VIEW]}

    lists = calls.of("list_access_requests")
    assert len(lists) == 2
    assert lists[0]["owner_agent_id"] == str(AGENT_ID)
    assert lists[0]["status"] == "pending"
    assert lists[1]["owner_agent_id"] == str(AGENT_ID)
    assert lists[1].get("status") is None

    approved = await _request(
        app,
        "POST",
        f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
        json={"decision": "approve", "ttl_seconds": 600},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json() == APPROVED_VIEW

    denied = await _request(
        app,
        "POST",
        f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
        json={"decision": "deny", "note": "no"},
    )
    assert denied.status_code == 200, denied.text
    assert denied.json() == DENIED_VIEW

    decisions = calls.of("decide_access_request")
    assert len(decisions) == 2
    assert decisions[0]["tenant_id"] == TENANT_ID
    assert decisions[0]["request_id"] == str(REQUEST_ID)
    assert decisions[0]["decision"] == "approve"
    assert decisions[0]["ttl_seconds"] == 600
    assert decisions[0]["decider"] == Grantor("agent", str(AGENT_ID))
    assert decisions[1]["decision"] == "deny"
    assert decisions[1].get("ttl_seconds") is None
    assert decisions[1]["note"] == "no"
    assert decisions[1]["decider"] == Grantor("agent", str(AGENT_ID))

    for body in (
        {"decision": "deny", "ttl_seconds": 60},
        {"decision": "maybe"},
    ):
        response = await _request(
            app,
            "POST",
            f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
            json=body,
        )
        assert response.status_code == 422, (body, response.text)
        assert response.json()["code"] == "mintkey:validation_failed"
        assert response.json()["title"] == "Invalid request body"
    assert len(calls.of("decide_access_request")) == 2


class _AuditSession:
    """A session enough for ``record_denied_operation``."""

    def __init__(self) -> None:
        self.statements: list[tuple[str, Any]] = []
        self.commits = 0

    async def __aenter__(self) -> "_AuditSession":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        return None

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> Any:
        self.statements.append((" ".join(str(statement).split()), params))
        return SimpleNamespace(fetchone=lambda: None)

    async def commit(self) -> None:
        self.commits += 1


class _AuditFactory:
    """Stand-in for ``AsyncSessionLocal`` handing out recording sessions."""

    def __init__(self) -> None:
        self.sessions: list[_AuditSession] = []
        self.calls = 0

    def __call__(self) -> _AuditSession:
        self.calls += 1
        session = _AuditSession()
        self.sessions.append(session)
        return session


@pytest.mark.asyncio
@pytest.mark.l4("C-1de391e7")
async def test_C_1de391e7_consumers_are_refused_the_incoming_routes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    _patch_routes(
        monkeypatch,
        module,
        calls,
        list_=_unexpected,
        decide=_unexpected,
    )
    factory = _AuditFactory()
    audit = AsyncMock()
    monkeypatch.setattr(
        agent_principal, "AsyncSessionLocal", factory, raising=False
    )
    monkeypatch.setattr(
        agent_principal, "audit_emit", audit, raising=False
    )
    app = _make_app(module, CONSUMER)

    listed = await _request(
        app, "GET", "/v1/agent/incoming-access-requests"
    )
    assert listed.status_code == 403, listed.text
    assert listed.json()["code"] == "mintkey:role_forbidden"

    decided = await _request(
        app,
        "POST",
        f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
        json={"decision": "approve"},
    )
    assert decided.status_code == 403, decided.text
    assert decided.json()["code"] == "mintkey:role_forbidden"

    assert calls.of("list_access_requests") == []
    assert calls.of("decide_access_request") == []
    assert factory.calls == 2
    assert audit.await_count == 2
    operations = [
        call.kwargs["payload"]["operation"] for call in audit.await_args_list
    ]
    assert operations == [
        "GET /v1/agent/incoming-access-requests",
        f"POST /v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
    ]
    for call in audit.await_args_list:
        assert call.kwargs["event_type"] == "agent.operation.denied"
        assert call.kwargs["tenant_id"] == TENANT_ID


# ---------------------------------------------------------------------------
# C-9e455bd8 — the decision ttl is checked
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-9e455bd8")
async def test_C_9e455bd8_the_decision_ttl_is_checked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    ttl_calls: list[object] = []

    def check_ttl(value: object) -> int | None:
        ttl_calls.append(value)
        return _spec_ttl(value)

    _patch_routes(
        monkeypatch,
        module,
        calls,
        decide=lambda **kwargs: APPROVED_VIEW,
        check_ttl=check_ttl,
    )
    app = _make_app(module, PUBLISHER)

    invalid = [
        (59, "ttl_out_of_range"),
        (7776001, "ttl_out_of_range"),
        ("600", "ttl_not_integer"),
        (True, "ttl_not_integer"),
    ]
    for value, reason in invalid:
        response = await _request(
            app,
            "POST",
            f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
            json={"decision": "approve", "ttl_seconds": value},
        )
        assert response.status_code == 422, (value, response.text)
        assert response.json() == {
            "code": "mintkey:invalid_ttl",
            "title": "Invalid ttl_seconds",
            "reason": reason,
        }, (value, response.text)
    assert calls.of("decide_access_request") == []

    for value in (60, 7776000):
        response = await _request(
            app,
            "POST",
            f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
            json={"decision": "approve", "ttl_seconds": value},
        )
        assert response.status_code == 200, (value, response.text)
        assert response.json() == APPROVED_VIEW

    decisions = calls.of("decide_access_request")
    assert len(decisions) == 2
    assert decisions[0]["ttl_seconds"] == 60
    assert decisions[1]["ttl_seconds"] == 7776000
    assert ttl_calls == [59, 7776001, "600", True, 60, 7776000]


# ---------------------------------------------------------------------------
# C-98555fc9 — errors keep their code
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-98555fc9")
async def test_C_98555fc9_errors_keep_their_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    errors = [
        AccessRequestError(
            409,
            "request_not_pending",
            "Request not pending",
            status="approved",
        ),
        AccessRequestError(
            422,
            "invalid_expires_at",
            "Invalid expires_at",
            reason="expires_at_in_past",
        ),
    ]

    def decide(**kwargs: Any) -> dict[str, Any]:
        raise errors.pop(0)

    _patch_routes(
        monkeypatch,
        module,
        calls,
        decide=decide,
        check_ttl=_spec_ttl,
    )
    app = _make_app(module, PUBLISHER)

    not_pending = await _request(
        app,
        "POST",
        f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
        json={"decision": "approve", "ttl_seconds": 600},
    )
    assert not_pending.status_code == 409, not_pending.text
    assert not_pending.json() == {
        "code": "mintkey:request_not_pending",
        "title": "Request not pending",
        "status": "approved",
    }

    bad_expiry = await _request(
        app,
        "POST",
        f"/v1/agent/incoming-access-requests/{REQUEST_WIRE}/decision",
        json={"decision": "approve", "ttl_seconds": 600},
    )
    assert bad_expiry.status_code == 422, bad_expiry.text
    assert bad_expiry.json() == {
        "code": "mintkey:invalid_expires_at",
        "title": "Invalid expires_at",
        "reason": "expires_at_in_past",
    }
