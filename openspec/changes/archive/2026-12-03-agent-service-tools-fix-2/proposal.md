# Proposal: fix 2 for agent-service-tools

## Why
Requested by CiprianSpot, 2026-12-03T02:33:15Z in FB-001 (behaviour): Read in the code: enforce_tool_role (apps/mcp-server/src/mcp_server/policy/roles.py ~75-105) calls audit_emit on the request session from get_db_session without set_tenant_context, while the other audited MCP tools set it first and audit_events has the row security policy tenant_isolation on app.current_tenant (007-audit-events.yaml); the event is written with actor_id, target_id and target_type None and payload agent_id as the raw UUID, while the schema definition requires target_type agent and an agent_ wire id. A failed write is only logged. The tests patch audit_emit.

The verifier found problems in `agent-service-tools` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-a9a25cb1 (major): Feedback FB-001 (behaviour): A refused publisher tool call is recorded in the caller's audit chain

## Impact
The code and the tests of `agent-service-tools`.
