"""
The publisher tools reach admin-api with the caller's key.

Requirement: agent-service-tools › The publisher tools reach admin-api with
the caller's key

  - the list and the call follow the role (C-bb36f149)
  - a publisher call is forwarded (C-05228945)
  - the key forms and a detail that never echoes a value (C-8c9c559b)
  - bad arguments and failures (C-01e2aba7)
  - a request without an agent key (C-fe23d416)

The role registry of agent-tool-roles is exercised here too, because the
publisher tools depend on it:

  - the sets (C-08af5473)
  - allowed, refused and unknown (C-d5bfd0f4)
  - the record fails (C-97f1af1f)

The tools are reached exactly as an agent reaches them: JSON-RPC through
``create_app()`` and ``httpx.ASGITransport`` (as ``test_tools_list_trim.py``
does), and the REST routes by the same client. ``AdminApiClient.agent_request``
is patched to record what the tools forward.

Sources:
  - ``openspec/changes/agent-service-tools/spec.md`` — the five scenarios
  - ``openspec/changes/agent-service-tools/design.md`` — D1, D3, D4, D5
  - ``openspec/changes/agent-tool-roles/spec.md`` — the registry
"""
from __future__ import annotations

import asyncio
import json
import logging
import secrets
from contextlib import contextmanager
from typing import Any, Iterator
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.policy import roles

# mk_agent_x, built at run time so the file holds no whole key shape.
_AGENT_KEY = "mk_" + "agent_" + "x"
_AGENT_ID = "agent_00000000000000000000000000"
_TENANT_ID = "11111111-2222-3333-4444-555555555555"

_CONSUMER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "consumer"}
_PUBLISHER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "publisher"}
_NO_ROLE_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID}

_TEN_EXISTING = frozenset(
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

_FOUR_PUBLISHER = frozenset(
    {
        "mintkey_service_create",
        "mintkey_service_update",
        "mintkey_service_set_credential",
        "mintkey_list_my_services",
    }
)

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


class _RaisingAudit:
    """An async ``audit_emit`` whose write always fails."""

    async def __call__(self, *args: Any, **kwargs: Any) -> None:
        raise RuntimeError("audit write failed")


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


def _assert_invalid_params(resp: httpx.Response, detail: str) -> None:
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["code"] == "mintkey:invalid_params"
    assert body["title"] == "Invalid parameters"
    assert body["detail"] == detail


def _registered_tool_names() -> set[str]:
    """The names actually offered by ``TOOLS``."""
    from mcp_server.tools.jsonrpc import TOOLS

    return {tool["name"] for tool in TOOLS}


# ---------------------------------------------------------------------------
# The registry the tools depend on (agent-tool-roles)
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-08af5473")
def test_C_08af5473_the_two_sets_name_consumer_and_publisher_tools() -> None:
    """The 13 consumer and 22 publisher names, and none of the forbidden ones."""
    consumer = getattr(roles, "CONSUMER_TOOLS", None)
    publisher = getattr(roles, "PUBLISHER_TOOLS", None)

    assert isinstance(consumer, frozenset)
    assert isinstance(publisher, frozenset)
    assert len(consumer) == 13
    assert len(publisher) == 22
    assert consumer <= publisher
    assert _FOUR_PUBLISHER <= publisher
    assert _FOUR_PUBLISHER.isdisjoint(consumer)

    assert not any("transfer" in name or "role" in name for name in publisher)
    assert {name for name in publisher if "delete" in name} == {"secret_delete"}
    assert {name for name in publisher if "credential" in name} == {
        "mintkey_service_set_credential"
    }
    assert _FOUR_PUBLISHER <= _registered_tool_names()


def _enforce(session: Any, agent_ctx: dict[str, Any], tool_name: str) -> Any:
    return asyncio.run(roles.enforce_tool_role(session, agent_ctx, tool_name))


@pytest.mark.l4("C-d5bfd0f4")
def test_C_d5bfd0f4_publisher_is_allowed_and_consumer_is_refused() -> None:
    """The publisher is allowed, the consumer is refused, and each refusal is recorded."""
    session = AsyncMock()
    recorder = _AuditRecorder()
    publisher_ctx = {"agent_id": _AGENT_ID, "role": "publisher"}
    consumer_ctx = {"agent_id": _AGENT_ID, "role": "consumer"}

    with patch("mcp_server.policy.roles.audit_emit", new=recorder, create=True):
        assert _enforce(session, publisher_ctx, "mintkey_service_create") is None
        refused_calls = _enforce(session, consumer_ctx, "mintkey_service_create")
        assert _enforce(session, consumer_ctx, "mintkey_request_token") is None
        refused_unknown = _enforce(session, publisher_ctx, "mintkey_made_up")

    assert refused_calls is not None
    assert refused_unknown is not None
    create_body = json.loads(refused_calls.body)
    unknown_body = json.loads(refused_unknown.body)
    for response, body in (
        (refused_calls, create_body),
        (refused_unknown, unknown_body),
    ):
        assert response.status_code == 403
        assert body["code"] == "mintkey:role_forbidden"
        assert body["title"] == "Role not allowed"
    assert create_body["tool"] == "mintkey_service_create"
    assert unknown_body["tool"] == "mintkey_made_up"

    events = recorder.bound()
    assert [event["payload"]["operation"] for event in events] == [
        "mintkey_service_create",
        "mintkey_made_up",
    ]
    assert all(event["event_type"] == "agent.operation.denied" for event in events)

    assert roles.agent_role({}) == "consumer"
    assert roles.agent_role({"role": "admin"}) == "consumer"
    assert roles.agent_role(None) == "consumer"
    assert _FOUR_PUBLISHER <= _registered_tool_names()


@pytest.mark.l4("C-97f1af1f")
def test_C_97f1af1f_a_failed_audit_write_still_refuses(caplog: Any) -> None:
    """A failed record is logged and the 403 is still answered."""
    session = AsyncMock()
    consumer_ctx = {"agent_id": _AGENT_ID, "role": "consumer"}

    with (
        caplog.at_level(logging.WARNING),
        patch(
            "mcp_server.policy.roles.audit_emit",
            new=_RaisingAudit(),
            create=True,
        ),
    ):
        result = _enforce(session, consumer_ctx, "mintkey_service_create")

    assert result is not None
    assert result.status_code == 403
    body = json.loads(result.body)
    assert body["code"] == "mintkey:role_forbidden"
    assert body["title"] == "Role not allowed"
    assert any(
        record.levelno >= logging.WARNING for record in caplog.records
    ), [record.getMessage() for record in caplog.records]
    assert _FOUR_PUBLISHER <= _registered_tool_names()


# ---------------------------------------------------------------------------
# agent-service-tools
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-bb36f149")
def test_C_bb36f149_tools_list_follows_the_role() -> None:
    """Consumer and no-role lists hide the four; a publisher list shows them."""
    consumer_names = _tool_names(_CONSUMER_CTX)
    no_role_names = _tool_names(_NO_ROLE_CTX)
    publisher_names = _tool_names(_PUBLISHER_CTX)

    assert _TEN_EXISTING <= consumer_names
    assert _FOUR_PUBLISHER.isdisjoint(consumer_names)
    assert _TEN_EXISTING <= no_role_names
    assert _FOUR_PUBLISHER.isdisjoint(no_role_names)
    assert _TEN_EXISTING <= publisher_names
    assert _FOUR_PUBLISHER <= publisher_names


@pytest.mark.l4("C-bb36f149")
def test_C_bb36f149_a_consumer_call_is_refused() -> None:
    """A consumer's create call answers -32003, records one event and forwards nothing."""
    recorder = AsyncMock(return_value=httpx.Response(201, json={"id": "svc_1"}))
    audit = _AuditRecorder()
    arguments = {
        "name": "svc",
        "base_url": "https://example.test",
        "auth_scheme": "bearer_token",
    }
    with (
        _app_for(_CONSUMER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
        patch("mcp_server.policy.roles.audit_emit", new=audit, create=True),
    ):
        resp = _send_tool(app, "mintkey_service_create", arguments)

    body = resp.json()
    assert body["error"]["code"] == -32003
    assert body["error"]["data"]["code"] == "mintkey:role_forbidden"
    assert recorder.await_count == 0

    events = audit.bound()
    assert len(events) == 1
    assert events[0]["event_type"] == "agent.operation.denied"
    assert events[0]["payload"]["operation"] == "mintkey_service_create"


@pytest.mark.l4("C-05228945")
def test_C_05228945_a_publisher_call_is_forwarded() -> None:
    """Each publisher tool is forwarded with its method, path, key and body."""
    answer = {"ok": True}
    recorder = AsyncMock(return_value=httpx.Response(201, json=answer))
    calls = [
        (
            "mintkey_service_create",
            {
                "name": "svc",
                "base_url": "https://example.test",
                "auth_scheme": "bearer_token",
            },
            "POST",
            "/v1/agent/services",
            {
                "name": "svc",
                "base_url": "https://example.test",
                "auth_scheme": "bearer_token",
            },
        ),
        (
            "mintkey_service_update",
            {"service_id": "svc_abc", "description": "d"},
            "PATCH",
            "/v1/agent/services/svc_abc",
            {"description": "d"},
        ),
        (
            "mintkey_service_set_credential",
            {"service_id": "svc_abc", "value": "v", "header_name": "Authorization"},
            "PUT",
            "/v1/agent/services/svc_abc/credential",
            {"value": "v", "header_name": "Authorization"},
        ),
        (
            "mintkey_list_my_services",
            {},
            "GET",
            "/v1/agent/services",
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
    assert len(recorded) == 4
    for call, (_, _, method, path, expected_body) in zip(recorded, calls):
        bound = _bind_agent_request(call)
        assert bound["method"] == method
        assert bound["path"] == path
        assert bound["api_key"] == _AGENT_KEY
        assert bound.get("json") == expected_body


@pytest.mark.l4("C-8c9c559b")
def test_C_8c9c559b_both_key_forms_forward_the_caller_key() -> None:
    """Bearer and X-API-Key both forward the caller's key to the list route."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={"services": []}))
    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        bearer = _send(
            app,
            "GET",
            "/v1/tools/list_my_services",
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )
        x_api_key = _send(
            app,
            "GET",
            "/v1/tools/list_my_services",
            headers={"X-API-Key": _AGENT_KEY},
        )

    assert bearer.status_code == 200, bearer.text
    assert x_api_key.status_code == 200, x_api_key.text
    assert recorder.await_count == 2
    for call in recorder.await_args_list:
        bound = _bind_agent_request(call)
        assert bound["api_key"] == _AGENT_KEY
        assert bound["method"] == "GET"
        assert bound["path"] == "/v1/agent/services"


@pytest.mark.l4("C-8c9c559b")
def test_C_8c9c559b_agent_request_sends_the_bearer_key() -> None:
    """``agent_request`` puts the caller's key in the Authorization header."""
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["url"] = str(request.url)
        seen["authorization"] = request.headers.get("Authorization", "")
        return httpx.Response(200, json={"ok": True})

    real_async_client = httpx.AsyncClient

    def factory(*args: Any, **kwargs: Any) -> httpx.AsyncClient:
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(*args, **kwargs)

    from mcp_server import admin_api_client as client_mod

    with patch.object(client_mod.httpx, "AsyncClient", new=factory):
        client = client_mod.AdminApiClient(base_url="http://admin-api.test")
        response = asyncio.run(
            client.agent_request(
                "POST",
                "/v1/agent/services",
                _AGENT_KEY,
                json={"name": "svc"},
            )
        )

    assert response.status_code == 200
    assert seen["method"] == "POST"
    assert seen["url"] == "http://admin-api.test/v1/agent/services"
    assert seen["authorization"] == f"Bearer {_AGENT_KEY}"


@pytest.mark.l4("C-8c9c559b")
def test_C_8c9c559b_a_detail_never_echoes_a_value(caplog: Any) -> None:
    """A refused credential argument names arguments, never the secret value."""
    canary = "canary-" + secrets.token_hex(12)
    recorder = AsyncMock(return_value=httpx.Response(200, json={}))
    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
        caplog.at_level(logging.DEBUG),
    ):
        headers = {"Authorization": f"Bearer {_AGENT_KEY}"}
        bad_id = _send(
            app,
            "POST",
            "/v1/tools/service_set_credential",
            json={"service_id": "a/b", "value": canary},
            headers=headers,
        )
        unknown_key = _send(
            app,
            "POST",
            "/v1/tools/service_set_credential",
            json={"service_id": "svc_abc", "value": canary, "note": canary},
            headers=headers,
        )

    assert bad_id.status_code == 422, bad_id.text
    assert unknown_key.status_code == 422, unknown_key.text
    assert bad_id.json()["detail"] == "invalid service_id"
    assert unknown_key.json()["detail"] == "unknown argument note"
    assert canary not in bad_id.text
    assert canary not in unknown_key.text
    assert recorder.await_count == 0
    assert all(
        canary not in record.getMessage() for record in caplog.records
    ), [record.getMessage() for record in caplog.records]


@pytest.mark.l4("C-01e2aba7")
def test_C_01e2aba7_bad_arguments_answer_422_without_forwarding() -> None:
    """Unsafe ids, a missing id and an unknown key are refused before forwarding."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={}))
    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        for bad_id in ("../internal/x", "a/b", "a?b", ".", ".."):
            resp = _send(
                app,
                "POST",
                "/v1/tools/service_update",
                json={"service_id": bad_id, "description": "d"},
                headers={"Authorization": f"Bearer {_AGENT_KEY}"},
            )
            _assert_invalid_params(resp, "invalid service_id")

        missing_id = _send(
            app,
            "POST",
            "/v1/tools/service_update",
            json={"description": "d"},
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )
        _assert_invalid_params(missing_id, "missing argument service_id")

        unknown_key = _send(
            app,
            "POST",
            "/v1/tools/service_create",
            json={
                "name": "svc",
                "base_url": "https://example.test",
                "auth_scheme": "bearer_token",
                "owner_agent_id": _AGENT_ID,
            },
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )
        _assert_invalid_params(unknown_key, "unknown argument owner_agent_id")

    assert recorder.await_count == 0


@pytest.mark.l4("C-01e2aba7")
def test_C_01e2aba7_a_safe_id_is_forwarded() -> None:
    """A safe dotted id goes into the path and is not repeated in the body."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={"id": "svc_my"}))
    with (
        _app_for(_PUBLISHER_CTX) as app,
        patch.object(AdminApiClient, "agent_request", new=recorder),
    ):
        resp = _send(
            app,
            "POST",
            "/v1/tools/service_update",
            json={"service_id": "my-svc.v2", "description": "d"},
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )

    assert resp.status_code == 200, resp.text
    recorded = recorder.await_args_list
    assert len(recorded) == 1
    bound = _bind_agent_request(recorded[0])
    assert bound["method"] == "PATCH"
    assert bound["path"] == "/v1/agent/services/my-svc.v2"
    assert bound["api_key"] == _AGENT_KEY
    assert bound["json"] == {"description": "d"}


@pytest.mark.l4("C-01e2aba7")
def test_C_01e2aba7_failures_map_to_the_relayed_status_or_502() -> None:
    """A below-500 answer is relayed; a 500 and a transport error become 502."""
    target_body = {
        "code": "mintkey:target_not_allowed",
        "title": "Target not allowed",
    }
    headers = {"Authorization": f"Bearer {_AGENT_KEY}"}
    with _app_for(_PUBLISHER_CTX) as app:
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(return_value=httpx.Response(400, json=target_body)),
        ):
            relayed = _send(app, "GET", "/v1/tools/list_my_services", headers=headers)
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(return_value=httpx.Response(500, json={"code": "x"})),
        ):
            server_error = _send(
                app, "GET", "/v1/tools/list_my_services", headers=headers
            )
        with patch.object(
            AdminApiClient,
            "agent_request",
            new=AsyncMock(side_effect=httpx.ConnectError("boom")),
        ):
            transport_error = _send(
                app, "GET", "/v1/tools/list_my_services", headers=headers
            )

    assert relayed.status_code == 400, relayed.text
    assert relayed.json() == target_body
    unavailable = {
        "code": "mintkey:admin_api_unavailable",
        "title": "Admin API unavailable",
    }
    for resp in (server_error, transport_error):
        assert resp.status_code == 502, resp.text
        assert resp.json() == unavailable


@pytest.mark.l4("C-fe23d416")
def test_C_fe23d416_rest_without_an_agent_key_answers_401() -> None:
    """No context and a context without a key both answer 401, without forwarding."""
    recorder = AsyncMock(return_value=httpx.Response(200, json={}))
    expected = {"code": "mintkey:auth_required", "title": "Agent key required"}

    with patch.object(AdminApiClient, "agent_request", new=recorder):
        with _app_for(None) as app:
            no_context = _send(app, "GET", "/v1/tools/list_my_services", headers={})
        with _app_for(_PUBLISHER_CTX) as app:

            @app.middleware("http")
            async def _inject_context(request: Any, call_next: Any) -> Any:
                request.state.agent_context = dict(_PUBLISHER_CTX)
                return await call_next(request)

            no_key = _send(app, "GET", "/v1/tools/list_my_services", headers={})

    for resp in (no_context, no_key):
        assert resp.status_code == 401, resp.text
        assert resp.json() == expected
    assert recorder.await_count == 0


def test_agent_key_from_request_reads_bearer_then_x_api_key() -> None:
    """The key reader takes Bearer first, then X-API-Key, else None."""
    from starlette.requests import Request

    from mcp_server.auth.agent_key import agent_key_from_request

    def make(headers: list[tuple[str, str]]) -> Request:
        raw = [(key.lower().encode(), value.encode()) for key, value in headers]
        return Request(
            {"type": "http", "method": "GET", "path": "/", "headers": raw}
        )

    other_key = "mk_" + "agent_" + "other"
    assert (
        agent_key_from_request(make([("Authorization", f"Bearer {_AGENT_KEY}")]))
        == _AGENT_KEY
    )
    assert agent_key_from_request(make([("X-API-Key", _AGENT_KEY)])) == _AGENT_KEY
    assert (
        agent_key_from_request(
            make(
                [
                    ("Authorization", f"Bearer {_AGENT_KEY}"),
                    ("X-API-Key", other_key),
                ]
            )
        )
        == _AGENT_KEY
    )
    assert (
        agent_key_from_request(
            make([("Authorization", "Bearer nope"), ("X-API-Key", _AGENT_KEY)])
        )
        == _AGENT_KEY
    )
    assert agent_key_from_request(make([])) is None
