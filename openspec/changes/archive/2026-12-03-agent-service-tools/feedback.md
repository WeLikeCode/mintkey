# Feedback — agent-service-tools

<!-- l4:feedback v1
Ask for changes here while the unit's branch is open. The easy way is `l4 feedback add` (see `l4 feedback --help`).
An item is read only when its **Status** is `submitted`; `draft` items wait and `withdrawn` items are ignored.
Kinds: refactor · duplication · tests · config · behaviour (see docs/feedback.md).
Do not change item IDs. Commit and push to the l4/… branch: the harness takes submitted items at its next
verification round, turns them into a fix unit and checks that each one was addressed. -->

<!-- l4:feedback-index:start -->
| ID | Status | Kind | Where | Feedback |
|----|--------|------|-------|----------|
| FB-001 | addressed | behaviour |  | A refused publisher tool call is recorded in the caller's audit chain |
<!-- l4:feedback-index:end -->

---

## FB-001: A refused publisher tool call is recorded in the caller's audit chain

- **Status:** addressed
- **Kind:** behaviour
- **Lesson:** no
- **By:** CiprianSpot, 2026-12-03T02:33:15Z

### Feedback
Read in the code: enforce_tool_role (apps/mcp-server/src/mcp_server/policy/roles.py ~75-105) calls audit_emit on the request session from get_db_session without set_tenant_context, while the other audited MCP tools set it first and audit_events has the row security policy tenant_isolation on app.current_tenant (007-audit-events.yaml); the event is written with actor_id, target_id and target_type None and payload agent_id as the raw UUID, while the schema definition requires target_type agent and an agent_ wire id. A failed write is only logged. The tests patch audit_emit.

### When / Then
- **When:** an agent whose role is not publisher calls one of the publisher tools (MCP tools/call or REST /v1/tools/*)
- **Then:** the answer is the 403 / JSON-RPC refusal as now, and exactly one agent.operation.denied event is stored in the caller's tenant audit chain, written with the caller's tenant as the session's tenant context like the other audited MCP tools, with actor and target the agent and its wire id, and the event validates against ev_agent_operation_denied in audit-event.schema.json; the unit tests assert those fields and the tenant context of the write

### Outcome
<!-- written by the harness -->
Addressed in round 4 at b74e90b620: roles.py enforce_tool_role calls set_tenant_context(session, tenant_id) before audit_emit with actor_id/target_id=agent UUID, target_type="agent", payload agent_id as db_uuid_to_wire wire id; test_audit_denied_role.py asserts these, the tenant set_config statement, and schema fields for both REST...
