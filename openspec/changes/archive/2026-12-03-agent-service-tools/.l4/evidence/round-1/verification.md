# Verification: openspec:agent-service-tools: FAIL (round 1)

traceability: not checked (an earlier step failed)

- Base: `9ca3263da68a732696ae5b831c2af943280bf0f5`
- Head: `ffda4530ab5c1f4ca432878fe5a325523c539010`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge, 0 call(s), prompt sha256 `-`

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 0.5 | base merged: staging@9ca3263da6 as ffda4530ab (1 commit) |
| 1 | integrity | failed | 1.8 | an inline suppression was not declared (+1 unfrozen by human answers); scope: 62 changed file(s), 46 held |
| 2 | build | not_run | 0.0 | an earlier step failed |
| 3 | tests | not_run | 0.0 | an earlier step failed |
| 4 | traceability | not_run | 0.0 | an earlier step failed |
| 4a | audit sampling | not_run | 0.0 | an earlier step failed |
| 5 | ui test generation | not_run | 0.0 | an earlier step failed |
| 6 | quality | not_run | 0.0 | an earlier step failed |
| 8 | s1 judge | not_run | 0.0 | an earlier step failed |
| 9 | judge | not_run | 0.0 | an earlier step failed |
| 10 | aggregation | ok | 0.0 | FAIL |

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 4 test file(s) compared with the base; changed in place, named by the task text: apps.mcp-server.tests.test_tools_list_trim::test_tools_list_no_titles (named by the task text, plan:agent-governance@14476cdb8d267924) |
| red-green freeze | ok | 3 task(s): red and green compared (+1 unfrozen by a delegate or an agent) |
| test path freeze | ok | 3 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | failed | 13 new suppression(s), 0 declared |
| tdd history | ok | 3 task(s); red tests passing at head: step 3 |
| python encoding | ok | 56 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | skipped | step 1 already failed |

## Tests unfrozen by a delegate or an agent (allowed, L4-IMP-002)

- apps/mcp-server/tests/test_service_publishing_tools.py (task 2.1, unfrozen by Q-001 (agent))

## Evidence

### Needs attention

- out of scope: `agent-tmp/gate-green.log` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/admin_api_client.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/auth/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/auth/agent_key.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/auth_schemes.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/cache/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/cache/discovery.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/changes/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/changes/subscriber.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/config/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/config/public_urls.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/db/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/db/session.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/main.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/middleware/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/middleware/otel.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/middleware/tenant.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/policy/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/policy/constraints.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/policy/grant_expiry.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/bootstrap.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/discovery.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_delete_email.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_download_attachment.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_fetch_message.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_list_emails.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_list_mailboxes.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_mark_email.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_move_email.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_search_messages.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/email_send.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/jsonrpc.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/landing.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/request_token.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/secret_delete.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/secret_get.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/secret_list.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/tools/secret_put.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/utils/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/utils/wire_ids.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/vault/__init__.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/vault/agent_secrets_client.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/vault/vault_pb2.py` (module `agent-tmp`)
- out of scope: `agent-tmp/redsrc/mcp_server/vault/vault_pb2_grpc.py` (module `agent-tmp`)

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `agent-tmp/gate-green.log` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/admin_api_client.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/auth/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/auth/agent_key.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/auth_schemes.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/cache/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/cache/discovery.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/changes/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/changes/subscriber.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/config/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/config/public_urls.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/db/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/db/session.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/main.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/middleware/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/middleware/otel.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/middleware/tenant.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/policy/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/policy/constraints.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/policy/grant_expiry.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/policy/roles.py` | agent-tmp | relevant | named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/bootstrap.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/discovery.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_delete_email.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_download_attachment.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_fetch_message.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_list_emails.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_list_mailboxes.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_mark_email.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_move_email.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_search_messages.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/email_send.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/jsonrpc.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/landing.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/request_token.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/secret_delete.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/secret_get.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/secret_list.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/tools/secret_put.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/utils/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/utils/wire_ids.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/vault/__init__.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/vault/agent_secrets_client.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/vault/vault_pb2.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `agent-tmp/redsrc/mcp_server/vault/vault_pb2_grpc.py` | agent-tmp | out_of_scope | module `agent-tmp` is not named in the spec |
| `apps/mcp-server/src/mcp_server/admin_api_client.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/auth/agent_key.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/main.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/policy/roles.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/jsonrpc.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/service_publishing.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/tests/test_roles_registry.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_service_publishing_tools.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_service_tools_contract.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_tools_list_trim.py` |  | relevant | named in the spec |
| `docs/architecture/contracts/mcp/tools.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/ledger/r-20261202T2203Z-13e5.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/ledger/r-20261203T0028Z-0a68.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/tasks.md` |  | none | exempt: harness, spec or documentation path |

### Changed functions

Diff coverage not run.

### Tests

Tests-ran check not run.

## Criteria

None judged.

## Findings

- [major, deterministic] an inline suppression was not declared: agent-tmp/redsrc/mcp_server/main.py:75 # noqa: BLE001, agent-tmp/redsrc/mcp_server/middleware/tenant.py:11 # noqa: F401, agent-tmp/redsrc/mcp_server/policy/constraints.py:20 # type: ignore[no-redef], agent-tmp/redsrc/mcp_server/tools/bootstrap.py:42 # type: ignore[assignment], agent-tmp/redsrc/mcp_server/tools/jsonrpc.py:627 # noqa: N801 (+8 more). Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Fix unit

Fix unit 1 is created for these tasks:
- F-6eb0cc43 an inline suppression was not declared

## Needs a human

- scope: `agent-tmp/gate-green.log` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/admin_api_client.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/auth/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/auth/agent_key.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/auth_schemes.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/cache/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/cache/discovery.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/changes/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/changes/subscriber.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/config/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/config/public_urls.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/db/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/db/session.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/main.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/middleware/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/middleware/otel.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/middleware/tenant.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/policy/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/policy/constraints.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/policy/grant_expiry.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/bootstrap.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/discovery.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_delete_email.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_download_attachment.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_fetch_message.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_list_emails.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_list_mailboxes.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_mark_email.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_move_email.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_search_messages.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/email_send.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/jsonrpc.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/landing.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/request_token.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/secret_delete.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/secret_get.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/secret_list.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/tools/secret_put.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/utils/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/utils/wire_ids.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/vault/__init__.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/vault/agent_secrets_client.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/vault/vault_pb2.py` changes module `agent-tmp`, which the spec does not name
- scope: `agent-tmp/redsrc/mcp_server/vault/vault_pb2_grpc.py` changes module `agent-tmp`, which the spec does not name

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
