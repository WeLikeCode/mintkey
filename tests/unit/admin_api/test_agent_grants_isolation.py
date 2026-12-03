"""Unit tests: the grant routes are agent routes for publishers.

Task 3.1 of agent-granted-access. The two scenarios of "The grant routes are
agent routes for publishers" decide:

  1. the three grant paths and methods exist on ``create_app()``, each carries
     ``require_agent_principal`` and neither operator session dependency, no
     ``/v1/agent`` route accepts DELETE or carries ``transfer`` or ``role`` in
     its path, and ``main.py`` does not mention ``agent_grants``;
  2. a consumer principal is refused 403 ``mintkey:role_forbidden`` on each
     route with one ``agent.operation.denied`` event per call whose operation
     is the request line sent and no grant statement, and a keyless request is
     refused 401 ``mintkey:auth_required``.

The grant routes are attached under the agent router of
``admin_api/api/agent.py``; ``main.py`` imports only that one router.

Sources:
  - `openspec/changes/agent-granted-access/spec.md` — The grant routes are
    agent routes for publishers
  - `openspec/changes/agent-granted-access/design.md` — D1, D13
"""

# ruff: noqa: E402 — admin-api and mintkey-models are imported after sys.path setup.
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock
from uuid import UUID

import pytest
from fastapi.routing import APIRoute
from httpx import ASGITransport, AsyncClient

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.auth import agent_principal
from admin_api.auth.agent_principal import (
    AgentPrincipal,
    require_agent_principal,
)
from admin_api.auth.sessions import (
    require_platform_admin_session,
    require_tenant_session,
)
from admin_api.db.deps import get_db_session
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-000000000022")
PERM_ID = UUID("00000000-0000-0000-0000-0000000000b1")

PERM_WIRE = db_uuid_to_wire(PERM_ID, "perm")

CONSUMER = AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="consumer")

AGENT_PREFIX = "/v1/agent"
GRANTS_PATH = "/v1/agent/grants"
REVOKE_PATH = f"/v1/agent/grants/{PERM_WIRE}/revoke"
REVOKE_TEMPLATE = "/v1/agent/grants/{grant_id}/revoke"
MAIN_PY = ADMIN_API_SRC / "admin_api" / "main.py"


# ---------------------------------------------------------------------------
# App and route helpers
# ---------------------------------------------------------------------------


def _build_app() -> Any:
    """Build the real app with the same env the authz architecture test uses."""
    os.environ.setdefault("MINTKEY_AUDIT_HMAC_KEY", "aa" * 32)
    os.environ.setdefault("MINTKEY_VAULT_BACKEND", "sqlite")

    from admin_api.main import create_app

    return create_app()


def _walk_dependency_calls(dependant: Any, visited: set[int] | None = None) -> set[Any]:
    """Collect every callable of a FastAPI dependency tree (see authz test)."""
    if visited is None:
        visited = set()
    calls: set[Any] = set()
    key = id(dependant)
    if key in visited:
        return calls
    visited.add(key)
    if dependant.call is not None:
        calls.add(dependant.call)
    for child in dependant.dependencies:
        calls |= _walk_dependency_calls(child, visited)
    return calls


def _effective_routes(app: Any) -> list[tuple[str, set[str], Any]]:
    """Return ``(full path, methods, dependant)`` for every real APIRoute.

    FastAPI 0.163 stores included routers as ``_IncludedRouter`` objects and
    exposes the flattened path through ``effective_route_contexts()``; nested
    includes (the agent router includes the grant sub-router) flatten too.
    """
    routes: list[tuple[str, set[str], Any]] = []
    for route in app.routes:
        original = getattr(route, "original_router", None)
        if original is not None:
            for context in route.effective_route_contexts():
                api_route = context.original_route
                if isinstance(api_route, APIRoute):
                    routes.append(
                        (
                            context.path,
                            set(api_route.methods or set()),
                            api_route.dependant,
                        )
                    )
            continue
        if isinstance(route, APIRoute):
            routes.append(
                (route.path, set(route.methods or set()), route.dependant)
            )
    return routes


def _is_agent_path(path: str) -> bool:
    return path == AGENT_PREFIX or path.startswith(AGENT_PREFIX + "/")


def _dependant_for(routes: list[tuple[str, set[str], Any]], path: str, method: str) -> Any:
    """The dependant of the route serving ``method path``, or fail the test."""
    matches = [
        dependant
        for route_path, methods, dependant in routes
        if route_path == path and method in methods
    ]
    assert matches, f"{method} {path} is not in create_app()'s route table"
    return matches[0]


# ---------------------------------------------------------------------------
# Recording fakes for the consumer scenario
# ---------------------------------------------------------------------------


class _Result:
    """The slice of a SQLAlchemy result a context statement returns."""

    def fetchone(self) -> Any:
        return None


class _RecordingSession:
    """An async-context-manager session recording statements and commits."""

    def __init__(self) -> None:
        self.statements: list[tuple[str, dict[str, Any]]] = []
        self.commits = 0

    async def __aenter__(self) -> "_RecordingSession":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        return None

    async def commit(self) -> None:
        self.commits += 1

    async def execute(
        self,
        statement: Any,
        params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> _Result:
        self.statements.append((" ".join(str(statement).split()), dict(params or {})))
        return _Result()


class _RecordingFactory:
    """Stand-in for ``AsyncSessionLocal`` that hands out one session."""

    def __init__(self, session: _RecordingSession) -> None:
        self.session = session
        self.calls = 0

    def __call__(self) -> _RecordingSession:
        self.calls += 1
        return self.session


def _consumer_app(route_session: _RecordingSession) -> Any:
    """The real app with the agent key resolved to a consumer principal."""

    app = _build_app()
    app.dependency_overrides[require_agent_principal] = lambda: CONSUMER

    async def _route_session() -> _RecordingSession:
        return route_session

    app.dependency_overrides[get_db_session] = _route_session
    return app


async def _send(app: Any, method: str, path: str) -> Any:
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path)


# ---------------------------------------------------------------------------
# C-a727770c — the route table obeys the family rules
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-a727770c")
def test_C_a727770c_grant_routes_follow_the_agent_family_rules() -> None:
    app = _build_app()
    routes = _effective_routes(app)

    agent_routes = [
        (path, methods, dependant)
        for path, methods, dependant in routes
        if _is_agent_path(path)
    ]
    assert agent_routes, "create_app() exposes no /v1/agent routes"

    methods_by_path: dict[str, set[str]] = {}
    for path, methods, _dependant in agent_routes:
        methods_by_path.setdefault(path, set()).update(methods)

    assert {"POST", "GET"} <= methods_by_path.get(GRANTS_PATH, set()), methods_by_path
    assert methods_by_path.get(REVOKE_TEMPLATE) == {"POST"}, methods_by_path

    for method, path in (
        ("POST", GRANTS_PATH),
        ("GET", GRANTS_PATH),
        ("POST", REVOKE_TEMPLATE),
    ):
        dependant = _dependant_for(routes, path, method)
        calls = _walk_dependency_calls(dependant)
        assert require_agent_principal in calls, (
            f"{method} {path} lacks require_agent_principal in its dependency tree"
        )
        assert require_tenant_session not in calls, (
            f"{method} {path} uses the operator tenant session"
        )
        assert require_platform_admin_session not in calls, (
            f"{method} {path} uses the operator platform-admin session"
        )

    for path, methods, _dependant in agent_routes:
        assert "DELETE" not in methods, f"{path} accepts DELETE"
        assert "transfer" not in path, f"{path} contains 'transfer'"
        assert "role" not in path, f"{path} contains 'role'"

    assert "agent_grants" not in MAIN_PY.read_text(), (
        "main.py imports the grant module instead of going through the agent router"
    )


# ---------------------------------------------------------------------------
# C-00830365 — consumers and keyless calls are refused
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-00830365")
@pytest.mark.asyncio
async def test_C_00830365_consumer_is_refused_on_each_grant_route(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    denial_session = _RecordingSession()
    factory = _RecordingFactory(denial_session)
    audit = AsyncMock()
    monkeypatch.setattr(agent_principal, "AsyncSessionLocal", factory)
    monkeypatch.setattr(agent_principal, "audit_emit", audit, raising=False)

    route_session = _RecordingSession()
    app = _consumer_app(route_session)

    requests = [
        ("POST", GRANTS_PATH),
        ("GET", GRANTS_PATH),
        ("POST", REVOKE_PATH),
    ]
    operations = [
        f"POST {GRANTS_PATH}",
        f"GET {GRANTS_PATH}",
        f"POST {REVOKE_PATH}",
    ]

    for method, path in requests:
        response = await _send(app, method, path)
        assert response.status_code == 403, (method, path, response.text)
        body = response.json()
        assert body["code"] == "mintkey:role_forbidden", (method, path, body)
        assert body["title"] == "Role not allowed", (method, path, body)

    assert audit.await_count == len(requests)
    recorded = [call.kwargs["payload"]["operation"] for call in audit.await_args_list]
    assert recorded == operations

    for call in audit.await_args_list:
        assert call.kwargs["event_type"] == "agent.operation.denied"
        assert call.kwargs["actor_type"] == "agent"
        assert call.kwargs["actor_id"] == AGENT_ID

    assert factory.calls == len(requests)
    for sql, _params in denial_session.statements:
        assert "set_config" in sql.lower()
        assert "permission_grants" not in sql.lower()

    assert route_session.statements == []


@pytest.mark.l4("C-00830365")
@pytest.mark.asyncio
async def test_C_00830365_keyless_request_is_refused() -> None:
    app = _build_app()

    response = await _send(app, "POST", GRANTS_PATH)

    assert response.status_code == 401, response.text
    assert response.json() == {
        "code": "mintkey:auth_required",
        "title": "Agent key required",
    }
