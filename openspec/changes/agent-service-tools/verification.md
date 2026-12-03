# Verification: openspec:agent-service-tools: FAIL (round 3)

traceability: not checked (an earlier step failed)

- Base: `9ca3263da68a732696ae5b831c2af943280bf0f5`
- Head: `b3bebbdc937f2965a19574b31a733cd55ed9f1b3`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge, 0 call(s), prompt sha256 `-`

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | failed | 0.7 | base staging@9ca3263da6 contained; Feedback FB-001 (behaviour): A refused publisher tool call is recorded in the caller's audit chain |
| 1 | integrity | not_run | 0.0 | an earlier step failed |
| 2 | build | not_run | 0.0 | an earlier step failed |
| 3 | tests | not_run | 0.0 | an earlier step failed |
| 4 | traceability | not_run | 0.0 | an earlier step failed |
| 4a | audit sampling | not_run | 0.0 | an earlier step failed |
| 5 | ui test generation | not_run | 0.0 | an earlier step failed |
| 6 | quality | not_run | 0.0 | an earlier step failed |
| 8 | s1 judge | not_run | 0.0 | an earlier step failed |
| 9 | judge | not_run | 0.0 | an earlier step failed |
| 10 | aggregation | ok | 0.0 | FAIL |

## Criteria

None judged.

## Findings

- [major, feedback] Feedback FB-001 (behaviour): A refused publisher tool call is recorded in the caller's audit chain: Read in the code: enforce_tool_role (apps/mcp-server/src/mcp_server/policy/roles.py ~75-105) calls audit_emit on the request session from get_db_session without set_tenant_context, while the other audited MCP tools set it first and audit_events has the row security policy tenant_isolation on app.current_tenant (007-audit-events.yaml); the event is written with actor_id, target_id and target_type None and payload agent_id as the raw UUID, while the schema definition requires target_type agent and an agent_ wire id. A failed write is only logged. The tests patch audit_emit.

## Fix unit

Fix unit 2 is created for these tasks:
- F-a9a25cb1 Feedback FB-001 (behaviour): A refused publisher tool call is recorded in the caller's audit chain

## New tests (red then green, `task.red_ok` in the ledger)

- `apps.mcp-server.tests.test_roles_registry::test_C_08af5473_sets_hold_the_consumer_and_publisher_names` (task 1.1): not in the report
- `apps.mcp-server.tests.test_roles_registry::test_C_97f1af1f_refusal_survives_a_failed_record` (task 1.1): not in the report
- `apps.mcp-server.tests.test_roles_registry::test_C_d5bfd0f4_allowed_refused_and_unknown` (task 1.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_a_safe_id_is_forwarded` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_bad_arguments_answer_422_without_forwarding` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_failures_map_to_the_relayed_status_or_502` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_05228945_a_publisher_call_is_forwarded` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_08af5473_the_two_sets_name_consumer_and_publisher_tools` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_a_detail_never_echoes_a_value` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_agent_request_sends_the_bearer_key` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_both_key_forms_forward_the_caller_key` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_97f1af1f_a_failed_audit_write_still_refuses` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_a_consumer_call_is_refused` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_tools_list_follows_the_role` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_d5bfd0f4_publisher_is_allowed_and_consumer_is_refused` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_fe23d416_rest_without_an_agent_key_answers_401` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_publishing_tools::test_agent_key_from_request_reads_bearer_then_x_api_key` (task 2.1): not in the report
- `apps.mcp-server.tests.test_service_tools_contract::test_C_9af8d1c4_contract_lists_the_four_publisher_tools` (task 3.1): not in the report

## Guard events

- guard.violation: apps/mcp-server/src/mcp_server/policy/roles.py
- guard.violation: apps/mcp-server/src/mcp_server/policy/roles.py
- guard.violation: apps/mcp-server/src/mcp_server/policy/roles.py
- guard.violation: apps/mcp-server/src/mcp_server/main.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.test_tamper: apps/mcp-server/tests/test_tools_list_trim.py
- guard.violation: apps/mcp-server/src/mcp_server/main.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/service_publishing.py
