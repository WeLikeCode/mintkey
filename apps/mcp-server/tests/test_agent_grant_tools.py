"""
The publisher grant tools reach the routes with the caller's key.

Requirement: agent-grant-tools › The publisher grant tools reach the routes
with the caller's key

  - the list and the call follow the role (C-e480d6c2)
  - a publisher call is forwarded (C-35831e56)
  - bad arguments and failures (C-0284dd9f)
  - the contract lists the tools (C-df445817)

The tools are reached exactly as an agent reaches them: JSON-RPC through
``create_app()`` and ``httpx.ASGITransport`` (as ``test_tools_list_trim.py``
does), and the REST routes by the same client. ``AdminApiClient.agent_request``
is patched to record what the tools forward. The contract is the hand-maintained
YAML catalog at ``docs/architecture/contracts/mcp/tools.yaml``.

Sources:
  - ``openspec/changes/agent-granted-access/specs/agent-grant-tools/spec.md``
  - ``openspec/changes/agent-granted-access/design.md`` — D1, D11, D13, D14
"""
from __future__ import annotations

import asyncio
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
import yaml
from httpx import ASGITransport, AsyncClient

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.tools.jsonrpc import TOOLS

# Built at run time so this file holds no whole key shape.
_AGENT_KEY = "mk_" + "agent_" + "x"
_AGENT_ID = "agent_" + "a" * 26
_GRANT_ID = "perm_" + "b" * 26
_TENANT_ID = "11111111-2222-3333-4444-555555555555"

_CONSUMER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "consumer"}
_PUBLISHER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "publisher"}
_NO_ROLE_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID}

_GRANT_TOOLS = frozenset(
    {
        "mintkey_grant_access",
        "mintkey_revoke_access",
        "mintkey_list_service_grants",
    }
)

_FOUR_SERVICE_TOOLS = frozenset(
    {
        "mintkey_service_create",
        "mintkey_service_update",
        "mintkey_service_set_credential",
        "mintkey_list_my_services",
    }
)

_CONSTRAINT_KEYS = frozenset(
    {
        "rate_limit",
        "time_window",
        "request_path_prefix",
        "source_ip_allowlist",
        "budget",
    }
)

_ADMIN_UNAVAILABLE = {
    "code": "mintkey:admin_api_unavailable",
    "title": "Admin API unavailable",
}

_AGENT_REQUEST_PARAMS = ("method", "path", "api_key", "json")

_AUDIT_PARAMS = (
    "session",
    "tenant_id",
    "event_type",
    "actor_id",
    "actor_type",
    "target_id",
    "target_type",
    "payload",
)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONTRACT_PATH = (
    _REPO_ROOT / "docs" / "architecture" / "contracts" / "mcp" / "tools.yaml"
)


class _AuditRecorder:
    """An async stand-in for ``audit_emit`` that keeps every call."""

    def __init__(self) -> None:
        self.calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        self.calls.append((args, kwargs))

    def bound(self) -> list[dict[str, Any]]:
        bound_calls: list[dict[str, Any]] = []
        for args, kwargs in self.calls:
            bound = dict(zip(_AUDIT_PARAMS, args))
            bound.update(kwargs)
            bound_calls.append(bound)
        return bound_calls


@contextmanager
def _app_for(context: dict[str, Any] | None) -> Iterator[Any]:
    """Build an app whose key check answers ``context`` (``None`` = invalid)."""
    import mcp_server.main as main_mod
    import mcp_server.tools.jsonrpc as jsonrpc_mod
    from mcp_server.db.session import get_db_session
    from mcp_server.main import create_app

    async def _validate(key: str) -> tuple[dict[str, Any] | None, str | None]:
        if context is None:
            return None, "invalid_key"
        return dict(context), None

    orig_main = main_mod.validate_agent_key
    orig_jsonrpc = jsonrpc_mod.validate_agent_key
    main_mod.validate_agent_key = _validate
    jsonrpc_mod.validate_agent_key = _validate
    try:
        app = create_app()

        async def _fake_db_session() -> Any:
            session = AsyncMock()
            result = MagicMock()
            result.fetchall.return_value = []
            result.fetchone.return_value = None
            session.execute = AsyncMock(return_value=result)
            yield session

        app.dependency_overrides[get_db_session] = _fake_db_session
        yield app
    finally:
        main_mod.validate_agent_key = orig_main
        jsonrpc_mod.validate_agent_key = orig_jsonrpc


def _send(app: Any, method: str, path: str, **kwargs: Any) -> httpx.Response:
    async def _run() -> httpx.Response:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(_run())


def _send_tool(
    app: Any, name: str, arguments: dict[str, Any]
) -> httpx.Response:
    return _send(
        app,
        "POST",
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 9,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        },
        headers={"Authorization": f"Bearer {_AGENT_KEY}"},
    )


def _tool_names(context: dict[str, Any] | None) -> set[str]:
    with _app_for(context) as app:
        resp = _send(
            app,
            "POST",
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )
    body = resp.json()
    assert "result" in body, body
    return {tool["name"] for tool in body["result"]["tools"]}


def _bind_agent_request(call: Any) -> dict[str, Any]:
    bound = dict(zip(_AGENT_REQUEST_PARAMS, call.args))
    bound.update(call.kwargs)
    return bound


def _valid_grant_arguments() -> dict[str, Any]:
    return {
        "service_id": "my-svc.v2",
        "agent_id": _AGENT_ID,
        "ttl_seconds": 3600,
        "action": "call",
        "constraints": {"rate_limit": {"requests": 10}},
    }


def _contract_entries() -> dict[str, dict[str, Any]]:
    contract = yaml.safe_load(_CONTRACT_PATH.read_text())
    return {entry["name"]: entry for entry in contract["tools"]}


def _find_contract_entry(
    entries: dict[str, dict[str, Any]], tool_name: str
) -> dict[str, Any]:
    """Find the catalog entry, with or without the ``mintkey_`` prefix."""
    for candidate in (tool_name, tool_name.removeprefix("mintkey_")):
        if candidate in entries:
            return entries[candidate]
    raise AssertionError(f"tools.yaml has no entry for {tool_name}")


# ---------------------------------------------------------------------------
# The list and the call follow the role
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-e480d6c2")
def test_C_e480d6c2_tools_list_follows_the_role() -> None:
    """Consumer and no-role lists hide the three; a publisher list shows all seven."""
    consumer_names = _tool_names(_CONSUMER_CTX)
    no_role_names = _tool_names(_NO_ROLE_CTX)
    publisher_names = _tool_names(_PUBLISHER_CTX)

    assert _GRANT_TOOLS.isdisjoint(consumer_names)
    assert _GRANT_TOOLS.isdisjoint(no_role_names)
    assert _GRANT_TOOLS <= publisher_names
    assert _FOUR_SERVICE_TOOLS <= publisher_names


@pytest.mark.l4("C-e480d6c2")
def test_C_e480d6c2_a_consumer_call_is_refused() -> None:
    """A consumer's grant call answers -32003, records one event and forwards nothing."""
    recorder = AsyncMock(
        return_value=httpx.Response(201, json={"id": _GRANT_ID})
    )
    audit = _AuditRecorder()
    with (
        _app_for(_CONSUMER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
        patch("mcp_server.policy.roles.audit_emit", new=audit, create=True),
    ):
        resp = _send_tool(app, "mintkey_grant_access", _valid_grant_arguments())

    body = resp.json()
    assert body["error"]["code"] == -32003
    assert body["error"]["data"]["code"] == "mintkey:role_forbidden"
    assert recorder.await_count == 0

    events = audit.bound()
    assert len(events) == 1
    assert events[0]["event_type"] == "agent.operation.denied"
    assert events[0]["payload"]["operation"] == "mintkey_grant_access"


# ---------------------------------------------------------------------------
# A publisher call is forwarded
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-35831e56")
def test_C_35831e56_a_publisher_call_is_forwarded() -> None:
    """Each grant tool is forwarded with its method, path, key and body."""
    answer = {"ok": True}
    recorder = AsyncMock(
        side_effect=[
            httpx.Response(201, json=answer),
            httpx.Response(200, json=answer),
            httpx.Response(200, json=answer),
        ]
    )
    grant_arguments = _valid_grant_arguments()
    calls = [
        (
            "mintkey_grant_access",
            grant_arguments,
            "POST",
            "/v1/agent/grants",
            grant_arguments,
        ),
        (
            "mintkey_revoke_access",
            {"grant_id": _GRANT_ID},
            "POST",
            f"/v1/agent/grants/{_GRANT_ID}/revoke",
            None,
        ),
        (
            "mintkey_list_service_grants",
            {"service_id": "my-svc.v2"},
            "GET",
            "/v1/agent/grants?service_id=my-svc.v2",
            None,
        ),
    ]

    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        for tool_name, arguments, _method, _path, _body in calls:
            resp = _send_tool(app, tool_name, arguments)
            body = resp.json()
            assert "error" not in body, body
            result = body["result"]
            assert result.get("isError") is not True, result
            assert json.loads(result["content"][0]["text"]) == answer

    recorded = recorder.await_args_list
    assert len(recorded) == 3
    for call, (_, _, method, path, expected_body) in zip(recorded, calls):
        bound = _bind_agent_request(call)
        assert bound["method"] == method
        assert bound["path"] == path
        assert bound["api_key"] == _AGENT_KEY
        assert bound.get("json") == expected_body


# ---------------------------------------------------------------------------
# Bad arguments and failures
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-0284dd9f")
def test_C_0284dd9f_bad_arguments_answer_422_without_forwarding() -> None:
    """Unsafe ids, bad ttl, bad constraints, unknown keys and a missing key are refused."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={}))
    base = {
        "service_id": "my-svc.v2",
        "agent_id": _AGENT_ID,
        "ttl_seconds": 3600,
    }
    grant_cases: list[dict[str, Any]] = [
        {**base, "ttl_seconds": "3600"},
        {**base, "ttl_seconds": True},
        {**base, "ttl_seconds": 3600.5},
        {**base, "agent_id": "x"},
        {**base, "tenant_id": _TENANT_ID},
        {"agent_id": _AGENT_ID, "ttl_seconds": 3600},
        {**base, "constraints": []},
        {**base, "action": "a b"},
    ]
    headers = {"Authorization": f"Bearer {_AGENT_KEY}"}
    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        for arguments in grant_cases:
            resp = _send(
                app,
                "POST",
                "/v1/tools/grant_access",
                json=arguments,
                headers=headers,
            )
            _assert_invalid_params(resp)

        revoke = _send(
            app,
            "POST",
            "/v1/tools/revoke_access",
            json={"grant_id": "../x"},
            headers=headers,
        )
        _assert_invalid_params(revoke)

        listed = _send(
            app,
            "GET",
            "/v1/tools/list_service_grants",
            params={"service_id": "a/b"},
            headers=headers,
        )
        _assert_invalid_params(listed)

    assert recorder.await_count == 0


@pytest.mark.l4("C-0284dd9f")
def test_C_0284dd9f_failures_map_to_the_relayed_status_or_502() -> None:
    """A below-500 answer is relayed; a 500 and a transport error become 502."""
    conflict_body = {
        "code": "mintkey:grant_conflict",
        "title": "Grant conflict",
        "hint": "Revoke the live grant first.",
    }
    headers = {"Authorization": f"Bearer {_AGENT_KEY}"}
    with _app_for(_PUBLISHER_CTX) as app:
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(return_value=httpx.Response(409, json=conflict_body)),
        ):
            relayed = _send(
                app,
                "GET",
                "/v1/tools/list_service_grants",
                params={"service_id": "my-svc.v2"},
                headers=headers,
            )
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(return_value=httpx.Response(500, json={"code": "x"})),
        ):
            server_error = _send(
                app,
                "GET",
                "/v1/tools/list_service_grants",
                params={"service_id": "my-svc.v2"},
                headers=headers,
            )
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(side_effect=httpx.ConnectError("boom")),
        ):
            transport_error = _send(
                app,
                "GET",
                "/v1/tools/list_service_grants",
                params={"service_id": "my-svc.v2"},
                headers=headers,
            )

    assert relayed.status_code == 409, relayed.text
    assert relayed.json() == conflict_body
    for resp in (server_error, transport_error):
        assert resp.status_code == 502, resp.text
        assert resp.json() == _ADMIN_UNAVAILABLE


def _assert_invalid_params(resp: httpx.Response) -> None:
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["code"] == "mintkey:invalid_params"
    assert body["title"] == "Invalid parameters"
    assert body["detail"]


# ---------------------------------------------------------------------------
# The contract lists the tools
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-df445817")
def test_C_df445817_contract_lists_the_grant_tools() -> None:
    """Each grant tool is a publisher tool whose contract input keys match TOOLS."""
    entries = _contract_entries()
    tools_by_name = {tool["name"]: tool for tool in TOOLS}

    for tool_name in _GRANT_TOOLS:
        assert tool_name in tools_by_name, f"TOOLS has no {tool_name}"
        entry = _find_contract_entry(entries, tool_name)

        assert entry.get("x-mintkey-role") == "publisher", (
            f"{tool_name} is not a publisher tool in the contract"
        )

        contract_properties = entry["input_schema"]["properties"]
        tools_properties = tools_by_name[tool_name]["inputSchema"]["properties"]
        assert set(contract_properties) == set(tools_properties), (
            f"{tool_name} contract properties differ from TOOLS: "
            f"{sorted(contract_properties)} != {sorted(tools_properties)}"
        )

    tools_constraints = tools_by_name["mintkey_grant_access"]["inputSchema"][
        "properties"
    ]["constraints"]
    assert tools_constraints["type"] == "object"
    assert set(tools_constraints["properties"]) == _CONSTRAINT_KEYS
    for inner in tools_constraints["properties"].values():
        assert inner["type"] == "object"

    contract_constraints = _find_contract_entry(
        entries, "mintkey_grant_access"
    )["input_schema"]["properties"]["constraints"]
    assert contract_constraints["type"] == "object"
    assert set(contract_constraints["properties"]) == _CONSTRAINT_KEYS
