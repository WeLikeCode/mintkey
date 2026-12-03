# Proposal: fix 1 for agent-service-tools

## Why
The verifier found problems in `agent-service-tools` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-6eb0cc43 (major): an inline suppression was not declared: agent-tmp/redsrc/mcp_server/main.py:75 # noqa: BLE001, agent-tmp/redsrc/mcp_server/middleware/tenant.py:11 # noqa: F401, agent-tmp/redsrc/mcp_server/policy/constraints.py:20 # type: ignore(no-redef), agent-tmp/redsrc/mcp_server/tools/bootstrap.py:42 # type: ignore(assignment), agent-tmp/redsrc/mcp_server/tools/jsonrpc.py:627 # noqa: N801 (+8 more). Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Impact
The code and the tests of `agent-service-tools`.
