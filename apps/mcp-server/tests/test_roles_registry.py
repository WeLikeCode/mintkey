"""
The role registry decides which tools an agent sees and may call.

Requirement: agent-tool-roles › The role registry decides which tools an agent
sees and may call

  - the sets (C-08af5473)
  - allowed, refused and unknown (C-d5bfd0f4)
  - the record fails (C-97f1af1f)

The registry is ``mcp_server.policy.roles``. The expected names are literals
here, so a name missing from the module is an assertion failure rather than a
collection error.

Sources:
  - ``openspec/changes/agent-service-tools/spec.md`` — the three scenarios
  - ``openspec/changes/agent-service-tools/design.md`` — D1, D3
"""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from mcp_server.policy import roles

_AGENT_ID = "agent_00000000000000000000000000"

_CONSUMER_TOOLS = frozenset(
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
        "mintkey_request_access",
        "mintkey_list_my_access_requests",
        "mintkey_cancel_access_request",
    }
)

_PUBLISHER_TOOLS = _CONSUMER_TOOLS | frozenset(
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

# audit_emit's parameter order, so a recorded call can be read whether the
# implementation passes its arguments by position or by keyword.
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


def _enforce(session: Any, agent_ctx: dict[str, Any], tool_name: str) -> Any:
    return asyncio.run(roles.enforce_tool_role(session, agent_ctx, tool_name))


@pytest.mark.l4("C-08af5473")
def test_C_08af5473_sets_hold_the_consumer_and_publisher_names() -> None:
    """The two sets are the 13 and 22 names, consumer inside publisher."""
    consumer = getattr(roles, "CONSUMER_TOOLS", None)
    publisher = getattr(roles, "PUBLISHER_TOOLS", None)

    assert consumer == _CONSUMER_TOOLS
    assert publisher == _PUBLISHER_TOOLS
    assert consumer <= publisher

    assert len(_CONSUMER_TOOLS) == 13
    assert len(_PUBLISHER_TOOLS) == 22
    assert not any("transfer" in name or "role" in name for name in publisher)
    delete_names = {name for name in publisher if "delete" in name}
    credential_names = {name for name in publisher if "credential" in name}
    assert delete_names == {"secret_delete"}
    assert credential_names == {"mintkey_service_set_credential"}


@pytest.mark.l4("C-d5bfd0f4")
def test_C_d5bfd0f4_allowed_refused_and_unknown() -> None:
    """A role is allowed its tools, refused the others, and records refusals."""
    session = AsyncMock()
    recorder = _AuditRecorder()
    publisher_ctx = {"agent_id": _AGENT_ID, "role": "publisher"}
    consumer_ctx = {"agent_id": _AGENT_ID, "role": "consumer"}

    with patch("mcp_server.policy.roles.audit_emit", new=recorder, create=True):
        assert _enforce(session, publisher_ctx, "mintkey_service_create") is None
        refused_create = _enforce(
            session, consumer_ctx, "mintkey_service_create"
        )
        assert _enforce(session, consumer_ctx, "mintkey_request_token") is None
        refused_unknown = _enforce(session, publisher_ctx, "mintkey_made_up")

    assert refused_create is not None
    assert refused_unknown is not None
    create_body = json.loads(refused_create.body)
    unknown_body = json.loads(refused_unknown.body)

    for response, body in (
        (refused_create, create_body),
        (refused_unknown, unknown_body),
    ):
        assert response.status_code == 403
        assert body["code"] == "mintkey:role_forbidden"
        assert body["title"] == "Role not allowed"
        assert body["required_role"] == "publisher"
        assert isinstance(body["hint"], str) and body["hint"]

    assert create_body["tool"] == "mintkey_service_create"
    assert create_body["role"] == "consumer"
    assert unknown_body["tool"] == "mintkey_made_up"
    assert unknown_body["role"] == "publisher"

    events = recorder.bound()
    assert len(events) == 2
    assert [event["payload"]["operation"] for event in events] == [
        "mintkey_service_create",
        "mintkey_made_up",
    ]
    for event in events:
        assert event["session"] is session
        assert event["event_type"] == "agent.operation.denied"
        assert event["actor_type"] == "agent"
        assert event["payload"]["agent_id"] == _AGENT_ID
    assert events[0]["payload"]["role"] == "consumer"
    assert events[1]["payload"]["role"] == "publisher"

    assert roles.agent_role({}) == "consumer"
    assert roles.agent_role({"role": "admin"}) == "consumer"
    assert roles.agent_role(None) == "consumer"
    assert roles.agent_role({"role": "publisher"}) == "publisher"


@pytest.mark.l4("C-97f1af1f")
def test_C_97f1af1f_refusal_survives_a_failed_record(caplog) -> None:
    """A failing audit write is logged and the 403 is still answered."""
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
    assert body["tool"] == "mintkey_service_create"
    assert body["role"] == "consumer"
    assert any(
        record.levelno >= logging.WARNING for record in caplog.records
    ), f"expected a logged failure, got {[record.message for record in caplog.records]}"
