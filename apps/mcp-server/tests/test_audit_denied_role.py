"""
A refused publisher tool call is recorded in the caller's audit chain.

Requirement: agent-service-tools › A refused publisher tool call is recorded
in the caller's audit chain — feedback FB-001 (C-86385a34)

  - an agent whose role is not publisher calls one of the publisher tools,
    over MCP ``tools/call`` or over REST ``/v1/tools/*``; the answer is the
    same refusal as before, and exactly one ``agent.operation.denied`` event
    is written in the caller's tenant context with the agent as actor and
    target and its canonical wire id in the payload, and it validates against
    ``ev_agent_operation_denied`` in the audit event contract.

The event is captured at ``mcp_server.policy.roles.audit_emit`` so the test
can read the fields the refusal actually writes, and the session's statements
are recorded so the test can see the tenant context of that write.

Sources:
  - ``openspec/changes/agent-service-tools-fix-2/specs/agent-service-tools/spec.md``
  - ``openspec/changes/agent-service-tools/feedback.md`` — FB-001
  - ``docs/architecture/contracts/events/audit-event.schema.json``
    — ``$defs/ev_agent_operation_denied`` and ``$defs/agent_id``
"""
from __future__ import annotations

import asyncio
import json
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch
from uuid import UUID

import httpx
import pytest
from httpx import ASGITransport, AsyncClient

from mcp_server.utils.wire_ids import db_uuid_to_wire

# mk_agent_x, built at run time so the file holds no whole key shape.
_AGENT_KEY = "mk_" + "agent_" + "x"
_AGENT_UUID = UUID("00000000-0000-0000-0000-0000000000a1")
_AGENT_ID = str(_AGENT_UUID)
_TENANT_UUID = UUID("00000000-0000-0000-0000-000000000001")
_TENANT_ID = str(_TENANT_UUID)

_CONSUMER_CTX = {
    "agent_id": _AGENT_ID,
    "tenant_id": _TENANT_ID,
    "role": "consumer",
}

_AGENT_WIRE_ID = db_uuid_to_wire(_AGENT_UUID, "agent")

_CREATE_ARGUMENTS = {
    "name": "svc",
    "base_url": "https://example.test",
    "auth_scheme": "bearer_token",
}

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

_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "architecture"
    / "contracts"
    / "events"
    / "audit-event.schema.json"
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


class _RecordingSession:
    """Records the statements the refused call runs on its request session."""

    def __init__(self) -> None:
        self.statements: list[tuple[str, dict[str, Any]]] = []

    async def execute(
        self,
        statement: Any,
        params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> Any:
        self.statements.append(
            (" ".join(str(statement).split()), dict(params or {}))
        )
        return None


@contextmanager
def _app_for(
    context: dict[str, Any] | None, session: _RecordingSession
) -> Iterator[Any]:
    """Build an app whose key check answers ``context`` and using ``session``."""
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


def _tenant_context_statements(
    session: _RecordingSession,
) -> list[tuple[str, dict[str, Any]]]:
    return [
        (sql, params)
        for sql, params in session.statements
        if "app.current_tenant" in sql
    ]


def _assert_event_matches_schema(event: dict[str, Any]) -> None:
    """Check the event against ``$defs/ev_agent_operation_denied``."""
    schema: dict[str, Any] = json.loads(_SCHEMA_PATH.read_text())
    definition = schema["$defs"]["ev_agent_operation_denied"]
    properties = definition["properties"]
    payload_schema = properties["payload"]

    assert event["event_type"] == properties["event_type"]["const"]
    assert event["target_type"] == properties["target_type"]["const"]

    payload = event["payload"]
    assert set(payload_schema["required"]) <= set(payload)
    assert set(payload) <= set(payload_schema["properties"])
    assert payload["role"] in payload_schema["properties"]["role"]["enum"]
    assert len(payload["operation"]) <= payload_schema["properties"][
        "operation"
    ]["maxLength"]
    assert re.fullmatch(
        schema["$defs"]["agent_id"]["pattern"], payload["agent_id"]
    ), payload["agent_id"]


def _assert_one_denial(
    audit: _AuditRecorder, session: _RecordingSession
) -> None:
    """Exactly one denial, for this agent, in the caller's tenant, schema-valid."""
    events = audit.bound()
    assert len(events) == 1, events
    event = events[0]

    assert event["session"] is session
    assert event["tenant_id"] == _TENANT_UUID
    assert event["event_type"] == "agent.operation.denied"
    assert event["actor_id"] == _AGENT_UUID
    assert event["actor_type"] == "agent"
    assert event["target_id"] == _AGENT_UUID
    assert event["target_type"] == "agent"
    assert event["payload"] == {
        "agent_id": _AGENT_WIRE_ID,
        "role": "consumer",
        "operation": "mintkey_service_create",
    }
    assert event["payload"]["agent_id"] != _AGENT_ID

    _assert_event_matches_schema(event)

    tenant_statements = _tenant_context_statements(session)
    assert len(tenant_statements) == 1, session.statements
    sql, params = tenant_statements[0]
    assert "set_config('app.current_tenant'" in sql
    assert params == {"tid": _TENANT_ID}


@pytest.mark.l4("C-86385a34")
def test_C_86385a34_a_refused_rest_call_is_recorded_in_the_tenant_chain() -> None:
    """A REST refusal answers 403 and writes one denial the schema accepts."""
    session = _RecordingSession()
    audit = _AuditRecorder()

    with (
        _app_for(_CONSUMER_CTX, session) as app,
        patch("mcp_server.policy.roles.audit_emit", new=audit),
    ):
        resp = _send(
            app,
            "POST",
            "/v1/tools/service_create",
            json=_CREATE_ARGUMENTS,
            headers={"Authorization": f"Bearer {_AGENT_KEY}"},
        )

    assert resp.status_code == 403, resp.text
    body = resp.json()
    assert body["code"] == "mintkey:role_forbidden"
    assert body["title"] == "Role not allowed"

    _assert_one_denial(audit, session)


@pytest.mark.l4("C-86385a34")
def test_C_86385a34_a_refused_mcp_call_is_recorded_in_the_tenant_chain() -> None:
    """An MCP tools/call refusal answers -32003 and writes one such denial."""
    session = _RecordingSession()
    audit = _AuditRecorder()

    with (
        _app_for(_CONSUMER_CTX, session) as app,
        patch("mcp_server.policy.roles.audit_emit", new=audit),
    ):
        resp = _send_tool(app, "mintkey_service_create", _CREATE_ARGUMENTS)

    body = resp.json()
    assert body["error"]["code"] == -32003
    assert body["error"]["data"]["code"] == "mintkey:role_forbidden"

    _assert_one_denial(audit, session)
