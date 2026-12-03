"""Unit tests: the operator access-request routes.

Task 4.2 of agent-access-requests. The three scenarios of "The operator
request routes" other than the registration one decide:

  1. list and get;
  2. approve and deny as an operator;
  3. no session, extra keys.

The production router does not exist in the red step, so ``_routes_module``
fails by assertion until ``admin_api.api.access_requests`` gives one. The
service functions are patched at the route module; the flat operator error
body comes from the real ``validation_error_handler`` of ``main.py``. The
no-session scenario builds the router without the ``require_tenant_session``
override, so the real dependency answers its own 401 before any statement.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md`
    — The operator request routes
  - `openspec/changes/agent-access-requests/design.md` — D1, D3, D4, D5, D6
  - `openspec/changes/agent-access-requests/tasks.md` — task 4.2
"""

# ruff: noqa: E402 — the service packages are imported after sys.path setup.
from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from httpx import ASGITransport, AsyncClient

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.api.permissions import validation_error_handler
from admin_api.auth.sessions import get_session_context, require_tenant_session
from admin_api.db.deps import get_db_session
from admin_api.services.access_requests import AccessRequestError
from admin_api.services.grants import Grantor
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
OPERATOR_ID = UUID("00000000-0000-0000-0000-0000000000f1")
AGENT_ID = UUID("00000000-0000-0000-0000-000000000022")
REQUEST_ID = UUID("00000000-0000-0000-0000-0000000000b1")
UNKNOWN_REQUEST_ID = UUID("00000000-0000-0000-0000-0000000000c2")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")

REQUEST_WIRE = db_uuid_to_wire(REQUEST_ID, "areq")
UNKNOWN_REQUEST_WIRE = db_uuid_to_wire(UNKNOWN_REQUEST_ID, "areq")
SERVICE_WIRE = db_uuid_to_wire(SERVICE_ID, "svc")
AGENT_WIRE = db_uuid_to_wire(AGENT_ID, "agent")

BASE = f"/v1/tenants/{TENANT_ID}/access-requests"

PENDING_VIEW = {"id": REQUEST_WIRE, "status": "pending"}
APPROVED_VIEW = {
    "id": REQUEST_WIRE,
    "status": "approved",
    "grant": {
        "id": "perm_x",
        "action": "call",
        "expires_at": "2026-12-03T13:00:00+00:00",
    },
}
DENIED_VIEW = {"id": REQUEST_WIRE, "status": "denied"}


# ---------------------------------------------------------------------------
# Fakes and helpers
# ---------------------------------------------------------------------------


def _routes_module() -> Any:
    """Return the route module; fail by assertion while it does not exist."""
    try:
        module = importlib.import_module("admin_api.api.access_requests")
    except ModuleNotFoundError:
        module = None
    assert module is not None, "admin_api.api.access_requests is missing"
    router = getattr(module, "router", None)
    assert router is not None, "admin_api.api.access_requests.router is missing"
    return module


class _Calls:
    """The calls the route makes to the rules, and the session statements."""

    def __init__(self) -> None:
        self.events: list[str] = []
        self.tenants: list[Any] = []
        self.kwargs: dict[str, list[dict[str, Any]]] = {}

    def of(self, name: str) -> list[dict[str, Any]]:
        return self.kwargs.get(name, [])


class _RecordingSession:
    """A session that records every statement and nothing else."""

    def __init__(self, events: list[str]) -> None:
        self.events = events
        self.statements: list[tuple[str, Any]] = []

    async def execute(
        self, statement: Any, params: Any = None, **kwargs: Any
    ) -> Any:
        self.statements.append((" ".join(str(statement).split()), params))
        self.events.append("statement")
        return SimpleNamespace(
            fetchone=lambda: None, fetchall=lambda: []
        )


def _unexpected(**kwargs: Any) -> Any:
    raise AssertionError(f"unexpected service call: {kwargs}")


def _outcome(handler: Any, kwargs: dict[str, Any]) -> Any:
    """Run a handler: an exception is raised, a value is returned."""
    if isinstance(handler, BaseException):
        raise handler
    if handler is None:
        raise AssertionError(f"unexpected service call: {kwargs}")
    return handler(**kwargs)


def _raise(error: AccessRequestError) -> Any:
    def handler(**kwargs: Any) -> Any:
        raise error

    return handler


def _patch_routes(
    monkeypatch: pytest.MonkeyPatch,
    module: Any,
    calls: _Calls,
    *,
    list_: Any = None,
    get: Any = None,
    decide: Any = None,
) -> None:
    """Patch the rule functions the route calls, recording each one."""

    def install(name: str, handler: Any) -> None:
        async def fake(*args: Any, **kwargs: Any) -> Any:
            calls.events.append(name)
            calls.kwargs.setdefault(name, []).append(kwargs)
            return _outcome(handler, kwargs)

        monkeypatch.setattr(module, name, fake, raising=False)

    install("list_access_requests", list_)
    install("get_access_request", get)
    install("decide_access_request", decide)


def _make_app(
    module: Any,
    *,
    calls: _Calls,
    context: Any = SimpleNamespace(
        operator_id=OPERATOR_ID, tenant_id=TENANT_ID
    ),
    auth_override: bool = True,
) -> FastAPI:
    """A test app with the route module and the session dependencies."""
    app = FastAPI()
    app.include_router(module.router)
    app.add_exception_handler(RequestValidationError, validation_error_handler)

    session = _RecordingSession(calls.events)

    async def _session() -> Any:
        yield session

    app.dependency_overrides[get_db_session] = _session
    if auth_override:

        async def _noop() -> None:
            return None

        async def _context() -> Any:
            return context

        app.dependency_overrides[require_tenant_session] = _noop
        app.dependency_overrides[get_session_context] = _context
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
    """Every rule call is preceded by its own tenant statement."""
    seen_tenant = False
    for event in calls.events:
        if event == "statement":
            seen_tenant = True
            continue
        assert seen_tenant, f"{event} ran before set_tenant_context"
        seen_tenant = False
    assert calls.tenants == []  # the real helper emits statements, not events


# ---------------------------------------------------------------------------
# C-dc1b1546 — list and get
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-dc1b1546")
async def test_C_dc1b1546_list_and_get(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()

    def get_request(**kwargs: Any) -> dict[str, Any]:
        if kwargs["request_id"] == str(REQUEST_ID):
            return PENDING_VIEW
        raise AccessRequestError(404, "not_found", "Access request not found")

    _patch_routes(
        monkeypatch,
        module,
        calls,
        list_=lambda **kwargs: [PENDING_VIEW],
        get=get_request,
    )
    app = _make_app(module, calls=calls)

    first = await _request(
        app,
        "GET",
        f"{BASE}?status=pending&owner_agent_id={AGENT_WIRE}",
    )
    assert first.status_code == 200, first.text
    assert first.json() == {"access_requests": [PENDING_VIEW]}

    lists = calls.of("list_access_requests")
    assert len(lists) == 1
    assert lists[0]["tenant_id"] == TENANT_ID
    assert lists[0]["status"] == "pending"
    assert lists[0]["owner_agent_id"] == str(AGENT_ID)

    weird = await _request(app, "GET", f"{BASE}?status=weird")
    assert weird.status_code == 422, weird.text
    assert weird.json()["mintkey:code"] == "validation_failed"
    assert len(calls.of("list_access_requests")) == 1

    undecodable = await _request(
        app, "GET", f"{BASE}?service_id=svc_xyz"
    )
    assert undecodable.status_code == 422, undecodable.text
    assert undecodable.json()["mintkey:code"] == "invalid_id"
    assert undecodable.json()["field"] == "service_id"
    assert len(calls.of("list_access_requests")) == 1

    slug = await _request(app, "GET", f"{BASE}?service_id=payments")
    assert slug.status_code == 422, slug.text
    assert slug.json()["mintkey:code"] == "invalid_id"
    assert slug.json()["field"] == "service_id"
    assert len(calls.of("list_access_requests")) == 1

    wire = await _request(
        app, "GET", f"{BASE}?service_id={SERVICE_WIRE}"
    )
    assert wire.status_code == 200, wire.text
    assert wire.json() == {"access_requests": [PENDING_VIEW]}
    lists = calls.of("list_access_requests")
    assert lists[1]["service_ref"] == SERVICE_WIRE

    everything = await _request(app, "GET", f"{BASE}?status=all")
    assert everything.status_code == 200, everything.text
    assert everything.json() == {"access_requests": [PENDING_VIEW]}
    lists = calls.of("list_access_requests")
    assert lists[2]["status"] is None

    got = await _request(app, "GET", f"{BASE}/{REQUEST_WIRE}")
    assert got.status_code == 200, got.text
    assert got.json() == PENDING_VIEW
    gets = calls.of("get_access_request")
    assert len(gets) == 1
    assert gets[0]["tenant_id"] == TENANT_ID
    assert gets[0]["request_id"] == str(REQUEST_ID)

    missing = await _request(
        app, "GET", f"{BASE}/{UNKNOWN_REQUEST_WIRE}"
    )
    assert missing.status_code == 404, missing.text
    assert missing.json()["mintkey:code"] == "not_found"

    _assert_tenant_before_each_service(calls)


# ---------------------------------------------------------------------------
# C-6b5e907f — approve and deny as an operator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-6b5e907f")
async def test_C_6b5e907f_approve_and_deny(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _routes_module()
    calls = _Calls()
    outcome: dict[str, Any] = {"handler": lambda **kwargs: APPROVED_VIEW}

    def decide(**kwargs: Any) -> dict[str, Any]:
        handler = outcome["handler"]
        return handler(**kwargs)

    _patch_routes(
        monkeypatch,
        module,
        calls,
        decide=decide,
    )
    app = _make_app(module, calls=calls)

    approved = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 600, "note": "ok"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json() == APPROVED_VIEW

    decisions = calls.of("decide_access_request")
    assert len(decisions) == 1
    assert decisions[0]["tenant_id"] == TENANT_ID
    assert decisions[0]["request_id"] == str(REQUEST_ID)
    assert decisions[0]["decision"] == "approve"
    assert decisions[0]["ttl_seconds"] == 600
    assert decisions[0]["note"] == "ok"
    assert decisions[0]["decider"] == Grantor("operator", str(OPERATOR_ID))

    outcome["handler"] = lambda **kwargs: DENIED_VIEW
    denied = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/deny",
        json={"note": "no"},
    )
    assert denied.status_code == 200, denied.text
    assert denied.json() == DENIED_VIEW

    decisions = calls.of("decide_access_request")
    assert decisions[1]["decision"] == "deny"
    assert decisions[1]["ttl_seconds"] is None
    assert decisions[1]["note"] == "no"
    assert decisions[1]["decider"] == Grantor(
        "operator", str(OPERATOR_ID)
    )

    outcome["handler"] = _raise(
        AccessRequestError(
            409,
            "request_not_pending",
            "Request not pending",
            status="approved",
        )
    )
    not_pending = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 600},
    )
    assert not_pending.status_code == 409, not_pending.text
    assert not_pending.json() == {
        "mintkey:code": "request_not_pending",
        "title": "Request not pending",
        "status": "approved",
    }

    outcome["handler"] = _raise(
        AccessRequestError(
            422,
            "invalid_expires_at",
            "Invalid expires_at",
            reason="expires_at_in_past",
        )
    )
    bad_expiry = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 600},
    )
    assert bad_expiry.status_code == 422, bad_expiry.text
    assert bad_expiry.json() == {
        "mintkey:code": "invalid_expires_at",
        "title": "Invalid expires_at",
        "reason": "expires_at_in_past",
    }

    decided_before = len(calls.of("decide_access_request"))
    bad_ttl = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 59},
    )
    assert bad_ttl.status_code == 422, bad_ttl.text
    assert bad_ttl.json() == {
        "mintkey:code": "invalid_ttl",
        "title": "Invalid ttl_seconds",
        "reason": "ttl_out_of_range",
    }
    assert len(calls.of("decide_access_request")) == decided_before

    outcome["handler"] = lambda **kwargs: APPROVED_VIEW
    anonymous_app = _make_app(module, calls=calls, context=None)
    anonymous = await _request(
        anonymous_app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 600},
    )
    assert anonymous.status_code == 200, anonymous.text
    decisions = calls.of("decide_access_request")
    assert decisions[-1]["decider"] == Grantor("operator", None)

    _assert_tenant_before_each_service(calls)


# ---------------------------------------------------------------------------
# C-0e6d573d — no session, extra keys
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-0e6d573d")
async def test_C_0e6d573d_no_session_and_extra_keys(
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

    no_session_app = _make_app(module, calls=calls, auth_override=False)
    no_session = await _request(no_session_app, "GET", BASE)
    assert no_session.status_code == 401, no_session.text
    assert calls.events == []
    assert calls.of("list_access_requests") == []

    app = _make_app(module, calls=calls)
    extra_key = await _request(
        app,
        "POST",
        f"{BASE}/{REQUEST_WIRE}/approve",
        json={"ttl_seconds": 60, "decision": "approve"},
    )
    assert extra_key.status_code == 422, extra_key.text
    assert extra_key.json()["mintkey:code"] == "validation_failed"
    assert calls.of("decide_access_request") == []
