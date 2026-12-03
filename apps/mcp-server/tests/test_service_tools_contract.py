"""
The contract lists the four publisher tools.

Requirement: agent-service-tools › The contract lists the four tools

  - the contract lists the tools (C-9af8d1c4)

The contract is the hand-maintained YAML catalog at
``docs/architecture/contracts/mcp/tools.yaml``; the tool descriptors the
server actually serves come from ``mcp_server.tools.jsonrpc.TOOLS``. The
catalog names the existing tools without the ``mintkey_`` prefix
(``list_services`` for ``mintkey_list_services``), so an entry is found by
its TOOLS name or by that name without the prefix.

Sources:
  - ``openspec/changes/agent-service-tools/spec.md`` — the scenario
  - ``openspec/changes/agent-service-tools/design.md`` — the interface keys
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from mcp_server.tools.jsonrpc import TOOLS

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CONTRACT_PATH = (
    _REPO_ROOT / "docs" / "architecture" / "contracts" / "mcp" / "tools.yaml"
)

_FOUR_PUBLISHER_TOOLS = (
    "mintkey_service_create",
    "mintkey_service_update",
    "mintkey_service_set_credential",
    "mintkey_list_my_services",
)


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


@pytest.mark.l4("C-9af8d1c4")
def test_C_9af8d1c4_contract_lists_the_four_publisher_tools() -> None:
    """Each of the four is in the catalog as publisher with matching input keys."""
    entries = _contract_entries()
    tools_by_name = {tool["name"]: tool for tool in TOOLS}

    for tool_name in _FOUR_PUBLISHER_TOOLS:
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
