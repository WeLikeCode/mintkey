"""
The shared forwarding helpers of the agent tools.

Requirement: agent-grant-tools › Shared helpers forward an agent tool call

  - guard and forward (C-20d099a7)
  - argument checks (C-e7b56cd1)

Sources:
  - ``openspec/changes/agent-granted-access/specs/agent-grant-tools/spec.md``
  - ``openspec/changes/agent-granted-access/design.md`` — D11, D13
"""
from __future__ import annotations

import asyncio
import json
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from starlette.requests import Request

from mcp_server.admin_api_client import AdminApiClient
from mcp_server.tools.agent_forward import (
    forward_agent_call,
    guard_agent_tool,
    matches_pattern,
)

# Built at run time so this file holds no whole key shape.
_AGENT_KEY = "mk_" + "agent_" + "x"
_AGENT_ID = "agent_00000000000000000000000000"
_TENANT_ID = "11111111-2222-3333-4444-555555555555"

_CONSUMER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "consumer"}
_PUBLISHER_CTX = {"agent_id": _AGENT_ID, "tenant_id": _TENANT_ID, "role": "publisher"}

_AUTH_REQUIRED = {"code": "mintkey:auth_required", "title": "Agent key required"}
_ADMIN_UNAVAILABLE = {
    "code": "mintkey:admin_api_unavailable",
    "title": "Admin API unavailable",
}

_SERVICE_ID_RE = r"^[A-Za-z0-9_.-]{1,128}$"

# agent_request's parameter order, so a recorded call can be read whether the
# implementation passes its arguments by position or by keyword.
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

_TOOL = "mintkey_grant_access"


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


def _request(headers: dict[str, str] | None = None) -> Request:
    """A minimal Starlette request carrying ``headers``."""
    raw = [
        (key.lower().encode(), value.encode())
        for key, value in (headers or {}).items()
    ]
    return Request({"type": "http", "method": "GET", "path": "/", "headers": raw})


def _bearer_request() -> Request:
    return _request({"Authorization": f"Bearer {_AGENT_KEY}"})


def _body(response: Any) -> Any:
    return json.loads(response.body)


def _bind_agent_request(call: Any) -> dict[str, Any]:
    bound = dict(zip(_AGENT_REQUEST_PARAMS, call.args))
    bound.update(call.kwargs)
    return bound


def _guard(
    session: Any,
    agent_ctx: dict[str, Any] | None,
    tool_name: str,
) -> Any:
    return asyncio.run(guard_agent_tool(session, agent_ctx, tool_name))


def _forward(
    request: Request,
    method: str,
    path: str,
    json_body: dict[str, Any] | None = None,
) -> Any:
    return asyncio.run(forward_agent_call(request, method, path, json_body))


@pytest.mark.l4("C-20d099a7")
def test_C_20d099a7_guard_checks_the_context_and_the_role() -> None:
    """No context is 401; a consumer is 403 and recorded; a publisher is allowed."""
    session = AsyncMock()
    recorder = _AuditRecorder()

    with patch("mcp_server.policy.roles.audit_emit", new=recorder, create=True):
        no_context = _guard(session, None, _TOOL)
        refused = _guard(session, _CONSUMER_CTX, _TOOL)
        allowed = _guard(session, _PUBLISHER_CTX, _TOOL)

    assert no_context is not None
    assert no_context.status_code == 401
    assert _body(no_context) == _AUTH_REQUIRED

    assert refused is not None
    assert refused.status_code == 403
    assert _body(refused)["code"] == "mintkey:role_forbidden"
    assert _body(refused)["tool"] == _TOOL

    assert allowed is None

    events = recorder.bound()
    assert len(events) == 1
    assert events[0]["event_type"] == "agent.operation.denied"
    assert events[0]["payload"]["operation"] == _TOOL


@pytest.mark.l4("C-20d099a7")
def test_C_20d099a7_forward_relays_below_500_and_maps_failures_to_502() -> None:
    """A below-500 body is relayed; non-JSON is ``{}``; 500 and errors are 502."""
    created = {"id": "perm_1", "agent_id": _AGENT_ID}
    missing = {"code": "mintkey:not_found", "title": "Grant not found"}
    recorder = AsyncMock(
        side_effect=[
            httpx.Response(201, json=created),
            httpx.Response(404, json=missing),
            httpx.Response(200, content=b"<not json>"),
            httpx.Response(500, json={"code": "boom"}),
            httpx.ConnectError("boom"),
        ]
    )

    with patch.object(AdminApiClient, "agent_request", new=recorder):
        created_resp = _forward(
            _bearer_request(),
            "POST",
            "/v1/agent/grants",
            {"service_id": "my-svc.v2"},
        )
        missing_resp = _forward(
            _bearer_request(), "GET", "/v1/agent/grants"
        )
        non_json = _forward(_bearer_request(), "GET", "/v1/agent/grants")
        server_error = _forward(_bearer_request(), "GET", "/v1/agent/grants")
        transport_error = _forward(_bearer_request(), "GET", "/v1/agent/grants")

    assert created_resp.status_code == 201
    assert _body(created_resp) == created
    assert missing_resp.status_code == 404
    assert _body(missing_resp) == missing
    assert non_json.status_code == 200
    assert _body(non_json) == {}
    for response in (server_error, transport_error):
        assert response.status_code == 502
        assert _body(response) == _ADMIN_UNAVAILABLE

    recorded = recorder.await_args_list
    assert len(recorded) == 5
    first = _bind_agent_request(recorded[0])
    assert first["method"] == "POST"
    assert first["path"] == "/v1/agent/grants"
    assert first["api_key"] == _AGENT_KEY
    assert first["json"] == {"service_id": "my-svc.v2"}


@pytest.mark.l4("C-20d099a7")
def test_C_20d099a7_forward_without_an_agent_key_answers_401() -> None:
    """A request with no agent key answers 401 without calling admin-api."""
    recorder = AsyncMock(return_value=httpx.Response(201, json={}))

    with patch.object(AdminApiClient, "agent_request", new=recorder):
        response = _forward(_request(), "POST", "/v1/agent/grants", {})

    assert response.status_code == 401
    assert _body(response)["code"] == "mintkey:auth_required"
    assert recorder.await_count == 0


@pytest.mark.l4("C-e7b56cd1")
def test_C_e7b56cd1_matches_pattern_accepts_only_a_clean_full_match() -> None:
    """A matching string is true; dots-only, slashes, empty and non-strings are false."""
    assert matches_pattern("my-svc.v2", _SERVICE_ID_RE) is True
    assert matches_pattern("..", _SERVICE_ID_RE) is False
    assert matches_pattern(".", _SERVICE_ID_RE) is False
    assert matches_pattern("a/b", _SERVICE_ID_RE) is False
    assert matches_pattern("", _SERVICE_ID_RE) is False
    assert matches_pattern(7, _SERVICE_ID_RE) is False
