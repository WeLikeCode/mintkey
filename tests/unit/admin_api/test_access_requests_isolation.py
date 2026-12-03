"""Unit tests: the access-request routes sit on the family routers.

Task 4.3 of agent-access-requests. The two scenarios it covers decide:

  1. the route table of "The agent request routes": the five access-request
     path/method entries exist under ``/v1/agent``, each carries
     ``require_agent_principal`` and neither operator session dependency, the
     two incoming routes also carry ``require_publisher_principal``, no agent
     route uses DELETE or names ``transfer``/``role``, and ``main.py`` does not
     mention ``agent_access_requests``;
  2. the registration scenario of "The operator request routes": ``main.py``
     imports ``router as access_requests_router`` from
     ``admin_api.api.access_requests`` and includes it once, the OpenAPI
     snapshot maps ``access_requests`` to its prefix, and the parity test
     passes.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md`
    — The agent request routes / The operator request routes
  - `openspec/changes/agent-access-requests/design.md` — D1, D6, D7
  - `openspec/changes/agent-access-requests/tasks.md` — task 4.3
"""

# ruff: noqa: E402 — admin-api and mintkey-models are imported after sys.path setup.
from __future__ import annotations

import ast
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest
from fastapi.routing import APIRoute

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.auth.agent_principal import (
    require_agent_principal,
    require_publisher_principal,
)
from admin_api.auth.sessions import (
    require_platform_admin_session,
    require_tenant_session,
)

MAIN_PY = ADMIN_API_SRC / "admin_api" / "main.py"
SNAPSHOT_PATH = REPO_ROOT / "tests" / "acceptance" / "openapi_snapshot.json"
PARITY_TEST_PATH = REPO_ROOT / "tests" / "acceptance" / "test_openapi_parity.py"

AGENT_PREFIX = "/v1/agent"

# The five access-request route entries of the agent family: four paths, with
# POST and GET sharing ``/v1/agent/access-requests``.
AGENT_REQUEST_ROUTES = [
    ("POST", "/v1/agent/access-requests"),
    ("GET", "/v1/agent/access-requests"),
    ("POST", "/v1/agent/access-requests/{request_id}/cancel"),
    ("GET", "/v1/agent/incoming-access-requests"),
    ("POST", "/v1/agent/incoming-access-requests/{request_id}/decision"),
]

INCOMING_PATHS = {
    "/v1/agent/incoming-access-requests",
    "/v1/agent/incoming-access-requests/{request_id}/decision",
}

METHODS_BY_PATH = {
    "/v1/agent/access-requests": {"POST", "GET"},
    "/v1/agent/access-requests/{request_id}/cancel": {"POST"},
    "/v1/agent/incoming-access-requests": {"GET"},
    "/v1/agent/incoming-access-requests/{request_id}/decision": {"POST"},
}


# ---------------------------------------------------------------------------
# App and route helpers
# ---------------------------------------------------------------------------


def _build_app() -> Any:
    """Build the real app with the env the authz architecture test uses."""
    os.environ.setdefault("MINTKEY_AUDIT_HMAC_KEY", "aa" * 32)
    os.environ.setdefault("MINTKEY_VAULT_BACKEND", "sqlite")

    from admin_api.main import create_app

    return create_app()


def _walk_dependency_calls(
    dependant: Any, visited: set[int] | None = None
) -> set[Any]:
    """Collect every callable of a FastAPI dependency tree."""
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
    includes flatten too.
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


def _imports_access_requests_router_once(main_source: str) -> bool:
    """True when main.py imports ``router as access_requests_router`` once."""
    tree = ast.parse(main_source)
    aliases = [
        (alias.name, alias.asname)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        and node.module == "admin_api.api.access_requests"
        for alias in node.names
    ]
    return aliases.count(("router", "access_requests_router")) == 1


def _includes_access_requests_router_once(main_source: str) -> bool:
    """True when main.py includes the operator router exactly once."""
    tree = ast.parse(main_source)
    includes = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "include_router"
        and node.args
        and isinstance(node.args[0], ast.Name)
        and node.args[0].id == "access_requests_router"
    ]
    return len(includes) == 1


def _run_openapi_parity_checks() -> None:
    """Load the acceptance parity test module and run its assertions."""
    spec = importlib.util.spec_from_file_location(
        "test_openapi_parity_under_test", PARITY_TEST_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    case = module.TestRouterStructure()
    case.test_main_py_registers_all_imported_routers()
    case.test_openapi_parity_snapshot()


# ---------------------------------------------------------------------------
# C-fde7e570 — the agent access-request route table
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-fde7e570")
def test_C_fde7e570_agent_request_route_table_follows_the_family_rules() -> None:
    app = _build_app()
    routes = _effective_routes(app)

    agent_routes = [
        (path, methods, dependant)
        for path, methods, dependant in routes
        if _is_agent_path(path)
    ]
    assert agent_routes, "create_app() exposes no /v1/agent routes"

    by_path: dict[str, list[tuple[str, set[str], Any]]] = {}
    for path, methods, dependant in agent_routes:
        by_path.setdefault(path, []).append((path, methods, dependant))

    for method, path in AGENT_REQUEST_ROUTES:
        matching = [
            entry for entry in by_path.get(path, []) if method in entry[1]
        ]
        assert matching, f"{method} {path} is missing"
        dependant = matching[0][2]
        calls = _walk_dependency_calls(dependant)
        assert require_agent_principal in calls, (
            f"{method} {path} lacks require_agent_principal"
        )
        assert require_tenant_session not in calls, (
            f"{method} {path} uses the operator tenant session"
        )
        assert require_platform_admin_session not in calls, (
            f"{method} {path} uses the operator platform-admin session"
        )
        if path in INCOMING_PATHS:
            assert require_publisher_principal in calls, (
                f"{method} {path} lacks require_publisher_principal"
            )

    methods_by_path: dict[str, set[str]] = {}
    for path, methods, _dependant in agent_routes:
        methods_by_path.setdefault(path, set()).update(methods)
    for path, expected in METHODS_BY_PATH.items():
        assert methods_by_path.get(path) == expected, (path, methods_by_path)

    for path, methods, _dependant in agent_routes:
        assert "DELETE" not in methods, f"{path} accepts DELETE"
        assert "transfer" not in path, f"{path} contains 'transfer'"
        assert "role" not in path, f"{path} contains 'role'"

    assert "agent_access_requests" not in MAIN_PY.read_text()


# ---------------------------------------------------------------------------
# C-ad633567 — the operator router is registered once
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-ad633567")
def test_C_ad633567_operator_request_router_is_registered_once() -> None:
    main_source = MAIN_PY.read_text()
    assert _imports_access_requests_router_once(main_source), (
        "main.py must import 'router as access_requests_router' from "
        "admin_api.api.access_requests exactly once"
    )
    assert _includes_access_requests_router_once(main_source), (
        "main.py must pass access_requests_router to app.include_router() "
        "exactly once"
    )

    snapshot = json.loads(SNAPSHOT_PATH.read_text())
    assert (
        snapshot.get("access_requests")
        == "/v1/tenants/{tenant_id}/access-requests"
    ), snapshot

    _run_openapi_parity_checks()
