"""
The access-request tools reach the routes with the caller's key.

Requirement: agent-access-request-routes › The request tools reach the routes
with the caller's key

  - the lists equal the registry (C-e864c534)
  - roles (C-7b01b69f)
  - publisher calls are forwarded (C-0238ad7e)
  - bad arguments and failures (C-008c7d6f)
  - the contract lists the tools (C-00c1d2bc)

The tools are reached exactly as an agent reaches them: JSON-RPC through
``create_app()`` and ``httpx.ASGITransport`` (as ``test_tools_list_trim.py``
does), and the REST routes by the same client with a Bearer agent key.
``AdminApiClient.agent_request`` is patched to record what the tools forward.
The contract is the hand-maintained YAML catalog at
``docs/architecture/contracts/mcp/tools.yaml``.

Sources:
  - ``openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md``
  - ``openspec/changes/agent-access-requests/design.md`` — D1, D4, D5, D6
"""
from __future__ import annotations

import asyncio
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qsl, urlsplit

import httpx
import pytest
import yaml
from httpx import ASGITransport, AsyncClient

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.policy import roles
from mcp_server.tools.jsonrpc import TOOLS

# Built at run time so this file holds no whole key shape.
_AGENT_KEY = "mk_" + "agent_" + "x"
_AGENT_ID = "agent_" + "a" * 26
_AREQ_ID = "areq_" + "b" * 26
_TENANT_ID = "11111111-2222-3333-4444-555555555555"

_CONSUMER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "consumer"}
_PUBLISHER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "publisher"}

_TEN_BASE = frozenset(
    {
        "mintkey_bootstrap",
        "mintkey_list_services",
        "mintkey_discover",
        "mintkey_describe_service",
        "mintkey_get_openapi",
        "mintkey_request_token",
        "secret_put",
        "secret_get",
        "secret_list",
        "secret_delete",
    }
)

_THREE_CONSUMER_ACCESS = frozenset(
    {
        "mintkey_request_access",
        "mintkey_list_my_access_requests",
        "mintkey_cancel_access_request",
    }
)

_NINE_PUBLISHER_ONLY = frozenset(
    {
        "mintkey_service_create",
        "mintkey_service_update",
        "mintkey_service_set_credential",
        "mintkey_list_my_services",
        "mintkey_grant_access",
        "mintkey_revoke_access",
        "mintkey_list_service_grants",
        "mintkey_list_incoming_access_requests",
        "mintkey_decide_access_request",
    }
)

_CONSUMER_TOOLS = _TEN_BASE | _THREE_CONSUMER_ACCESS
_PUBLISHER_TOOLS = _CONSUMER_TOOLS | _NINE_PUBLISHER_ONLY

_FIVE_TOOLS = {
    "mintkey_request_access": "consumer",
    "mintkey_list_my_access_requests": "consumer",
    "mintkey_cancel_access_request": "consumer",
    "mintkey_list_incoming_access_requests": "publisher",
    "mintkey_decide_access_request": "publisher",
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

_ADMIN_UNAVAILABLE = {
    "code": "mintkey:admin_api_unavailable",
    "title": "Admin API unavailable",
}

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


def _send_tool(app: Any, name: str, arguments: dict[str, Any]) -> httpx.Response:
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


def _tools_for(context: dict[str, Any] | None) -> list[dict[str, Any]]:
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
    return body["result"]["tools"]


def _tool_names(context: dict[str, Any] | None) -> set[str]:
    return {tool["name"] for tool in _tools_for(context)}


def _bind_agent_request(call: Any) -> dict[str, Any]:
    bound = dict(zip(_AGENT_REQUEST_PARAMS, call.args))
    bound.update(call.kwargs)
    return bound


def _split_path(path: str) -> tuple[str, dict[str, str]]:
    """Split a path into its path and its query parameters, order-free."""
    parts = urlsplit(path)
    return parts.path, dict(parse_qsl(parts.query))


def _assert_invalid_params(resp: httpx.Response) -> None:
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["code"] == "mintkey:invalid_params", body
    assert body["title"] == "Invalid parameters", body
    assert body["detail"], body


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
# The lists equal the registry
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-e864c534")
def test_C_e864c534_tools_list_equals_the_registry() -> None:
    """A consumer lists 13 and a publisher 22 tools, equal to the registry, no titles."""
    consumer_tools = _tools_for(_CONSUMER_CTX)
    publisher_tools = _tools_for(_PUBLISHER_CTX)
    consumer_names = {tool["name"] for tool in consumer_tools}
    publisher_names = {tool["name"] for tool in publisher_tools}

    assert consumer_names == _CONSUMER_TOOLS, sorted(_CONSUMER_TOOLS - consumer_names)
    assert len(consumer_names) == 13
    assert consumer_names == set(roles.CONSUMER_TOOLS)
    assert _THREE_CONSUMER_ACCESS <= consumer_names
    assert _NINE_PUBLISHER_ONLY.isdisjoint(consumer_names)

    assert publisher_names == _PUBLISHER_TOOLS, sorted(_PUBLISHER_TOOLS - publisher_names)
    assert len(publisher_names) == 22
    assert publisher_names == set(roles.PUBLISHER_TOOLS)
    assert _NINE_PUBLISHER_ONLY <= publisher_names
    assert {
        "mintkey_list_incoming_access_requests",
        "mintkey_decide_access_request",
    } <= publisher_names

    titled = [tool["name"] for tool in consumer_tools + publisher_tools if "title" in tool]
    assert not titled, f"These tools still have 'title': {titled}"


# ---------------------------------------------------------------------------
# Roles
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-7b01b69f")
def test_C_7b01b69f_consumer_is_refused_the_publisher_tools() -> None:
    """A consumer's two publisher tools answer -32003 and record; asking is forwarded."""
    answer = {"id": _AREQ_ID, "status": "pending"}
    recorder = AsyncMock(return_value=httpx.Response(201, json=answer))
    audit = _AuditRecorder()
    decide_arguments = {"request_id": _AREQ_ID, "decision": "approve"}
    request_arguments = {"service_id": "payments", "ttl_seconds": 3600}

    with (
        _app_for(_CONSUMER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
        patch("mcp_server.policy.roles.audit_emit", new=audit, create=True),
    ):
        decided = _send_tool(app, "mintkey_decide_access_request", decide_arguments)
        listed = _send_tool(app, "mintkey_list_incoming_access_requests", {})
        requested = _send_tool(app, "mintkey_request_access", request_arguments)

    for resp in (decided, listed):
        body = resp.json()
        assert "error" in body, body
        assert body["error"].get("code") == -32003, body
        assert body["error"].get("data", {}).get("code") == "mintkey:role_forbidden"

    events = audit.bound()
    assert len(events) == 2
    assert [event["payload"]["operation"] for event in events] == [
        "mintkey_decide_access_request",
        "mintkey_list_incoming_access_requests",
    ]
    assert all(
        event["event_type"] == "agent.operation.denied" for event in events
    )

    body = requested.json()
    assert "error" not in body, body
    result = body.get("result") or {}
    assert result.get("isError") is not True, result
    content = result.get("content") or [{}]
    assert json.loads(content[0].get("text", "{}")) == answer

    assert recorder.await_count == 1
    bound = _bind_agent_request(recorder.await_args_list[0])
    assert bound["method"] == "POST"
    assert bound["path"] == "/v1/agent/access-requests"
    assert bound["api_key"] == _AGENT_KEY
    assert bound["json"] == request_arguments


# ---------------------------------------------------------------------------
# Publisher calls are forwarded
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-0238ad7e")
def test_C_0238ad7e_publisher_calls_are_forwarded() -> None:
    """Each of the five tools forwards its method, path, key and body."""
    answer = {"ok": True}
    recorder = AsyncMock(
        side_effect=[
            httpx.Response(201, json=answer),
            httpx.Response(200, json=answer),
            httpx.Response(200, json=answer),
            httpx.Response(200, json=answer),
            httpx.Response(200, json=answer),
        ]
    )
    request_arguments = {
        "service_id": "payments",
        "ttl_seconds": 3600,
        "action": "call",
        "reason": "need it",
    }
    decide_arguments = {
        "request_id": _AREQ_ID,
        "decision": "approve",
        "ttl_seconds": 600,
        "note": "ok",
    }
    calls = [
        (
            "mintkey_request_access",
            request_arguments,
            "POST",
            "/v1/agent/access-requests",
            {},
            request_arguments,
        ),
        (
            "mintkey_list_my_access_requests",
            {"status": "pending"},
            "GET",
            "/v1/agent/access-requests",
            {"status": "pending"},
            None,
        ),
        (
            "mintkey_cancel_access_request",
            {"request_id": _AREQ_ID},
            "POST",
            f"/v1/agent/access-requests/{_AREQ_ID}/cancel",
            {},
            None,
        ),
        (
            "mintkey_list_incoming_access_requests",
            {"status": "all", "service_id": "payments"},
            "GET",
            "/v1/agent/incoming-access-requests",
            {"status": "all", "service_id": "payments"},
            None,
        ),
        (
            "mintkey_decide_access_request",
            decide_arguments,
            "POST",
            f"/v1/agent/incoming-access-requests/{_AREQ_ID}/decision",
            {},
            {
                "decision": "approve",
                "ttl_seconds": 600,
                "note": "ok",
            },
        ),
    ]

    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        for tool_name, arguments, _method, _path, _params, _body in calls:
            resp = _send_tool(app, tool_name, arguments)
            body = resp.json()
            assert "error" not in body, body
            result = body.get("result") or {}
            assert result.get("isError") is not True, result
            content = result.get("content") or [{}]
            assert json.loads(content[0].get("text", "{}")) == answer

    recorded = recorder.await_args_list
    assert len(recorded) == 5
    for call, (_, _, method, path, params, expected_body) in zip(recorded, calls):
        bound = _bind_agent_request(call)
        actual_path, actual_params = _split_path(bound["path"])
        assert bound["method"] == method
        assert actual_path == path
        assert actual_params == params
        assert bound["api_key"] == _AGENT_KEY
        assert bound.get("json") == expected_body


# ---------------------------------------------------------------------------
# Bad arguments and failures
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-008c7d6f")
def test_C_008c7d6f_bad_arguments_answer_422_without_forwarding() -> None:
    """Fourteen malformed arguments are refused before anything is forwarded."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={}))
    headers = {"Authorization": f"Bearer {_AGENT_KEY}"}
    request_cases: list[dict[str, Any]] = [
        {"service_id": "payments", "ttl_seconds": "3600"},
        {"service_id": "payments", "ttl_seconds": True},
        {"ttl_seconds": 3600},
        {"service_id": "a/b", "ttl_seconds": 3600},
        {"service_id": "payments", "ttl_seconds": 3600, "tenant_id": _TENANT_ID},
        {"service_id": "payments", "ttl_seconds": 3600, "reason": "x" * 501},
        {"service_id": "payments", "ttl_seconds": 3600, "reason": 7},
        {"service_id": "payments", "ttl_seconds": 3600, "action": "a b"},
    ]
    decide_cases: list[dict[str, Any]] = [
        {"request_id": _AREQ_ID, "decision": "maybe"},
        {"request_id": "../x", "decision": "approve"},
        {"request_id": _AREQ_ID, "decision": "deny", "note": "x" * 501},
        {"request_id": _AREQ_ID, "decision": "deny", "note": 5},
    ]

    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        for arguments in request_cases:
            resp = _send(
                app,
                "POST",
                "/v1/tools/request_access",
                json=arguments,
                headers=headers,
            )
            _assert_invalid_params(resp)

        for arguments in decide_cases:
            resp = _send(
                app,
                "POST",
                "/v1/tools/decide_access_request",
                json=arguments,
                headers=headers,
            )
            _assert_invalid_params(resp)

        bad_filter = _send(
            app,
            "GET",
            "/v1/tools/list_my_access_requests",
            params={"status": "weird"},
            headers=headers,
        )
        _assert_invalid_params(bad_filter)

        bad_type = _send_tool(
            app,
            "mintkey_list_incoming_access_requests",
            {"status": ["pending"]},
        )
        body = bad_type.json()
        assert "error" not in body, body
        result = body.get("result") or {}
        assert result.get("isError") is True, result
        text = (result.get("content") or [{}])[0].get("text", "")
        assert "HTTP 422" in text, text
        assert "mintkey:invalid_params" in text, text

    assert recorder.await_count == 0


@pytest.mark.l4("C-008c7d6f")
def test_C_008c7d6f_failures_map_to_the_relayed_status_or_502() -> None:
    """A below-500 answer is relayed; a 500 and a transport error become 502."""
    conflict_body = {
        "code": "mintkey:request_not_pending",
        "title": "Request not pending",
        "status": "approved",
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
                "/v1/tools/list_my_access_requests",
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
                "/v1/tools/list_my_access_requests",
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
                "/v1/tools/list_my_access_requests",
                headers=headers,
            )

    assert relayed.status_code == 409, relayed.text
    assert relayed.json() == conflict_body
    for resp in (server_error, transport_error):
        assert resp.status_code == 502, resp.text
        assert resp.json() == _ADMIN_UNAVAILABLE


# ---------------------------------------------------------------------------
# The contract lists the tools
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-00c1d2bc")
def test_C_00c1d2bc_contract_lists_the_five_tools() -> None:
    """Each tool has its role in the contract and matching input property keys."""
    entries = _contract_entries()
    tools_by_name = {tool["name"]: tool for tool in TOOLS}

    for tool_name, role in _FIVE_TOOLS.items():
        assert tool_name in tools_by_name, f"TOOLS has no {tool_name}"
        assert tool_name in entries or tool_name.removeprefix(
            "mintkey_"
        ) in entries, f"tools.yaml has no entry for {tool_name}"
        entry = _find_contract_entry(entries, tool_name)

        assert entry.get("x-mintkey-role") == role, (
            f"{tool_name} does not have the {role} role in the contract"
        )
        assert (
            tools_by_name[tool_name]["inputSchema"].get("additionalProperties")
            is False
        ), f"{tool_name} does not refuse an unknown argument"

        contract_properties = entry["input_schema"]["properties"]
        tools_properties = tools_by_name[tool_name]["inputSchema"]["properties"]
        assert set(contract_properties) == set(tools_properties), (
            f"{tool_name} contract properties differ from TOOLS: "
            f"{sorted(contract_properties)} != {sorted(tools_properties)}"
        )
