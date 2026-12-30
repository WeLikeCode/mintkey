"""
The agent-facing OpenAPI document matches the app's real routes.

docs/architecture/contracts/rest/agent-tools.openapi.yaml describes the four
/v1/tools/secret_* REST paths of the MCP server (ADR-0025, ADR-0035). This test
compares its paths, methods and query parameters (names and required flags)
with what the FastAPI app really serves, so the document cannot drift.

No DB, no Docker: only create_app() and FastAPI's own schema.
"""
from __future__ import annotations

from pathlib import Path

import yaml

_DOC = (
    Path(__file__).resolve().parents[3]
    / "docs" / "architecture" / "contracts" / "rest" / "agent-tools.openapi.yaml"
)
_PREFIX = "/v1/tools/secret_"
_METHODS = {"get", "post", "put", "patch", "delete"}


def _doc_operations() -> dict[tuple[str, str], dict[str, bool]]:
    """(path, METHOD) -> {query parameter name: required} from the document."""
    doc = yaml.safe_load(_DOC.read_text(encoding="utf-8"))
    ops: dict[tuple[str, str], dict[str, bool]] = {}
    for path, item in doc["paths"].items():
        for method, op in item.items():
            if method in _METHODS:
                ops[(path, method.upper())] = {
                    p["name"]: bool(p.get("required", False))
                    for p in op.get("parameters", [])
                    if p["in"] == "query"
                }
    return ops


def _app_operations() -> dict[tuple[str, str], dict[str, bool]]:
    """The same map from the routes create_app() really registers."""
    from mcp_server.main import create_app

    schema = create_app().openapi()
    ops: dict[tuple[str, str], dict[str, bool]] = {}
    for path, item in schema["paths"].items():
        if not path.startswith(_PREFIX):
            continue
        for method, op in item.items():
            if method in _METHODS:
                ops[(path, method.upper())] = {
                    p["name"]: bool(p.get("required", False))
                    for p in op.get("parameters", [])
                    if p["in"] == "query"
                }
    return ops


def test_document_lists_exactly_the_secret_tool_paths_and_methods() -> None:
    doc_ops = _doc_operations()
    app_ops = _app_operations()
    assert set(app_ops) == {
        ("/v1/tools/secret_put", "POST"),
        ("/v1/tools/secret_get", "GET"),
        ("/v1/tools/secret_list", "GET"),
        ("/v1/tools/secret_delete", "DELETE"),
    }, f"the app's secret routes changed: {sorted(app_ops)}"
    assert set(doc_ops) == set(app_ops)


def test_document_query_parameters_match_the_routes() -> None:
    doc_ops = _doc_operations()
    app_ops = _app_operations()
    for key, app_params in app_ops.items():
        assert doc_ops[key] == app_params, (
            f"{key}: document has {doc_ops[key]}, the route has {app_params}"
        )


def test_get_and_delete_take_secret_id_and_name_both_optional_on_the_wire() -> None:
    """Exactly one is enforced by the handler (422), so neither is required in the schema."""
    app_ops = _app_operations()
    for key in (("/v1/tools/secret_get", "GET"), ("/v1/tools/secret_delete", "DELETE")):
        assert app_ops[key] == {"secret_id": False, "name": False}, key
    assert app_ops[("/v1/tools/secret_list", "GET")] == {
        "after": False, "limit": False, "name": False,
    }
