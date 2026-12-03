"""
Unit tests: the audit contract lists the five access-request events.

Requirement: agent-access-requests › The audit contract lists the request events

  - scenario "the contract lists them": `ev_access_request_created`,
    `ev_access_request_approved`, `ev_access_request_denied`,
    `ev_access_request_cancelled` and `ev_access_request_expired` exist under
    `$defs` with exactly the payload property names the requirement gives
    (all required, `additionalProperties` false), each event type is a key of
    `discriminator.mapping` and its `$ref` is in `oneOf`, and the
    `target_type` enum contains `access_request`.

Sources:
  - `openspec/changes/agent-access-requests/specs/agent-access-requests/spec.md`
    — The audit contract lists the request events
  - `openspec/changes/agent-access-requests/design.md` — D1 (every state change
    writes its event)
  - `docs/architecture/contracts/events/audit-event.schema.json`
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "docs"
    / "architecture"
    / "contracts"
    / "events"
    / "audit-event.schema.json"
)

# definition name -> (event type, exactly the payload property names)
ACCESS_REQUEST_EVENTS: dict[str, tuple[str, set[str]]] = {
    "ev_access_request_created": (
        "access_request.created",
        {
            "request_id",
            "service_id",
            "requester_agent_id",
            "action",
            "requested_ttl_seconds",
        },
    ),
    "ev_access_request_approved": (
        "access_request.approved",
        {
            "request_id",
            "service_id",
            "requester_agent_id",
            "action",
            "grant_id",
            "expires_at",
            "decided_by_type",
            "decided_by_id",
        },
    ),
    "ev_access_request_denied": (
        "access_request.denied",
        {
            "request_id",
            "service_id",
            "requester_agent_id",
            "action",
            "decided_by_type",
            "decided_by_id",
            "decision_note",
        },
    ),
    "ev_access_request_cancelled": (
        "access_request.cancelled",
        {"request_id", "service_id", "requester_agent_id", "action"},
    ),
    "ev_access_request_expired": (
        "access_request.expired",
        {
            "request_id",
            "service_id",
            "requester_agent_id",
            "action",
            "pending_until",
        },
    ),
}


def _load_schema() -> dict[str, Any]:
    schema: dict[str, Any] = json.loads(SCHEMA_PATH.read_text())
    return schema


def _definition(schema: dict[str, Any], name: str) -> dict[str, Any]:
    assert name in schema["$defs"], f"{name} is missing from $defs"
    definition: dict[str, Any] = schema["$defs"][name]
    return definition


def _admits_null(property_schema: dict[str, Any]) -> bool:
    """Whether a property schema allows a JSON null value."""
    if property_schema.get("type") == "null":
        return True
    declared = property_schema.get("type")
    if isinstance(declared, list) and "null" in declared:
        return True
    for key in ("anyOf", "oneOf"):
        for option in property_schema.get(key, []):
            if isinstance(option, dict) and option.get("type") == "null":
                return True
    return False


def _one_of_refs(schema: dict[str, Any]) -> list[Any]:
    return [entry.get("$ref") for entry in schema["oneOf"] if isinstance(entry, dict)]


@pytest.mark.l4("C-35009e1e")
def test_C_35009e1e_definitions_pin_the_event_and_target() -> None:
    """C-35009e1e: each definition pins its event type and the request target."""
    schema = _load_schema()

    for name, (event_type, _) in ACCESS_REQUEST_EVENTS.items():
        definition = _definition(schema, name)
        assert definition["properties"]["event_type"]["const"] == event_type
        assert definition["properties"]["target_type"]["const"] == "access_request"

    assert "access_request" in schema["$defs"]["target_type"]["enum"]


@pytest.mark.l4("C-35009e1e")
def test_C_35009e1e_payloads_have_exactly_the_stated_properties() -> None:
    """C-35009e1e: each payload holds exactly the stated keys and rejects others."""
    schema = _load_schema()

    for name, (_, expected_properties) in ACCESS_REQUEST_EVENTS.items():
        payload = _definition(schema, name)["properties"]["payload"]

        assert payload["type"] == "object"
        assert payload["additionalProperties"] is False
        assert set(payload["properties"]) == expected_properties
        assert set(payload["required"]) == expected_properties


@pytest.mark.l4("C-35009e1e")
def test_C_35009e1e_nullable_decision_fields_admit_null() -> None:
    """C-35009e1e: the nullable decision fields of approved and denied admit null."""
    schema = _load_schema()

    approved = _definition(schema, "ev_access_request_approved")
    approved_properties = approved["properties"]["payload"]["properties"]
    assert _admits_null(approved_properties["decided_by_id"])

    denied = _definition(schema, "ev_access_request_denied")
    denied_properties = denied["properties"]["payload"]["properties"]
    assert _admits_null(denied_properties["decided_by_id"])
    assert _admits_null(denied_properties["decision_note"])


@pytest.mark.l4("C-35009e1e")
def test_C_35009e1e_events_are_mapped_and_in_one_of() -> None:
    """C-35009e1e: each event type maps to its definition and is listed in `oneOf`."""
    schema = _load_schema()

    mapping = schema["discriminator"]["mapping"]
    one_of_refs = _one_of_refs(schema)

    for name, (event_type, _) in ACCESS_REQUEST_EVENTS.items():
        ref = f"#/$defs/{name}"
        assert mapping.get(event_type) == ref
        assert ref in one_of_refs
