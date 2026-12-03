# Verification: openspec:agent-service-tools: PASS (round 4)

traceability: 10/10 criteria covered by a discriminating test

- Base: `9ca3263da68a732696ae5b831c2af943280bf0f5`
- Head: `b74e90b620da82e74dd4320ec00af6b7659bd264`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge (claude-sonnet-5-5), 2 call(s), prompt sha256 `a33738281b1c9be978d2a1cd39e1746a0a740ac348da698f4ea889bc164634c2`
- Judge replies of claude-judge (this unit, all rounds): valid 1, repaired 0, retried 1, discarded 0; this round: retried
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared), glm zhipu (declared), deepseek-free deepseek (declared)
- Cost: $1.8504

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 0.8 | base staging@9ca3263da6 contained |
| 1 | integrity | ok | 226.3 | 11 sub-checks (+1 unfrozen by human answers); scope: 36 changed file(s) |
| 2 | build | ok | 92.9 |  |
| 3 | tests | ok | 163.5 |  |
| 4 | traceability | ok | 0.1 | 10/10 criteria covered |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | ok | 0.0 | diff coverage not measured: coverage.py is not importable in the project environment |
| 8 | s1 judge | ok | 0.5 | 10/10 criteria judged by jev |
| 9 | judge | ok | 29.3 | 2 call(s) |
| 10 | aggregation | ok | 0.0 | PASS |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --directory apps/admin-api` | .l4-out/gates/r-20261203T0235Z-cebe/058-setup.log |
| setup | pass | `uv sync --frozen --directory packages/python/mintkey-models` | .l4-out/gates/r-20261203T0235Z-cebe/059-setup.log |
| setup | pass | `uv sync --frozen --directory apps/mcp-server` | .l4-out/gates/r-20261203T0235Z-cebe/060-setup.log |
| setup | pass | `sh .l4/gates/setup-go.sh` | .l4-out/gates/r-20261203T0235Z-cebe/061-setup.log |
| setup | pass | `pnpm --dir apps/admin-ui install --frozen-lockfile` | .l4-out/gates/r-20261203T0235Z-cebe/062-setup.log |
| lint | pass | `uv run --frozen --directory apps/admin-api ruff check src/` | .l4-out/gates/r-20261203T0235Z-cebe/063-lint.log |
| lint | pass | `uv run --frozen --directory packages/python/mintkey-models ruff check mintkey_models/` | .l4-out/gates/r-20261203T0235Z-cebe/064-lint.log |
| lint | pass | `uv run --frozen --directory apps/mcp-server ruff check src/` | .l4-out/gates/r-20261203T0235Z-cebe/065-lint.log |
| lint | pass | `sh .l4/gates/lint-go.sh` | .l4-out/gates/r-20261203T0235Z-cebe/066-lint.log |
| typecheck | pass | `uv run --frozen --directory apps/admin-api mypy --strict src/admin_api/` | .l4-out/gates/r-20261203T0235Z-cebe/067-typecheck.log |
| typecheck | pass | `uv run --frozen --directory packages/python/mintkey-models mypy --strict mintkey_models/` | .l4-out/gates/r-20261203T0235Z-cebe/068-typecheck.log |
| typecheck | pass | `pnpm --dir apps/admin-ui exec tsc --noEmit` | .l4-out/gates/r-20261203T0235Z-cebe/069-typecheck.log |
| test | pass | `sh .l4/gates/test.sh` | .l4-out/gates/r-20261203T0235Z-cebe/070-test.log |

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 5 test file(s) compared with the base; changed in place, named by the task text: apps.mcp-server.tests.test_tools_list_trim::test_tools_list_no_titles (named by the task text, plan:agent-governance@14476cdb8d267924) |
| red-green freeze | ok | 4 task(s): red and green compared (+1 unfrozen by a delegate or an agent) |
| test path freeze | ok | 5 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | skipped | no new suppression comment |
| tdd history | ok | 4 task(s); red tests passing at head: step 3 |
| python encoding | ok | 11 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | ok | 3110 of 3110 base tests pass on the unit's code with its 4 test and support files at the base (base: evidence) |

## Pre-existing tests changed with an allowance (L4-VER-031)

- apps/mcp-server/tests/test_service_publishing_tools.py kept at head for the run (task 2.1: unfrozen by Q-001)

## Tests unfrozen by a delegate or an agent (allowed, L4-IMP-002)

- apps/mcp-server/tests/test_service_publishing_tools.py (task 2.1, unfrozen by Q-001 (agent))

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-bb36f149 | agent-service-tools › The publisher tools reach admin-api with the caller's key › the list and the call follow the role | covered | apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_a_consumer_call_is_refused (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_tools_list_follows_the_role (passed, zero_value) | - | 0.92 |
| C-05228945 | agent-service-tools › The publisher tools reach admin-api with the caller's key › a publisher call is forwarded | covered | apps.mcp-server.tests.test_service_publishing_tools::test_C_05228945_a_publisher_call_is_forwarded (passed, zero_value) | - | 0.89 |
| C-8c9c559b | agent-service-tools › The publisher tools reach admin-api with the caller's key › the key forms and a detail that never echoes a value | covered | apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_a_detail_never_echoes_a_value (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_agent_request_sends_the_bearer_key (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::... | - | 0.94 |
| C-01e2aba7 | agent-service-tools › The publisher tools reach admin-api with the caller's key › bad arguments and failures | covered | apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_a_safe_id_is_forwarded (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_bad_arguments_answer_422_without_forwarding (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools... | - | 0.93 |
| C-fe23d416 | agent-service-tools › The publisher tools reach admin-api with the caller's key › a request without an agent key | covered | apps.mcp-server.tests.test_service_publishing_tools::test_C_fe23d416_rest_without_an_agent_key_answers_401 (passed, zero_value) | - | 0.92 |
| C-9af8d1c4 | agent-service-tools › The contract lists the four tools › the contract lists the tools | covered | apps.mcp-server.tests.test_service_tools_contract::test_C_9af8d1c4_contract_lists_the_four_publisher_tools (passed, red_assertion) | - | 0.89 |
| C-08af5473 | agent-tool-roles › The role registry decides which tools an agent sees and may call › the sets | covered | apps.mcp-server.tests.test_roles_registry::test_C_08af5473_sets_hold_the_consumer_and_publisher_names (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_08af5473_the_two_sets_name_consumer_and_publisher_tools (passed, pre_satisfied) | - | 0.90 |
| C-d5bfd0f4 | agent-tool-roles › The role registry decides which tools an agent sees and may call › allowed, refused and unknown | covered | apps.mcp-server.tests.test_roles_registry::test_C_d5bfd0f4_allowed_refused_and_unknown (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_d5bfd0f4_publisher_is_allowed_and_consumer_is_refused (passed, pre_satisfied) | - | 0.94 |
| C-97f1af1f | agent-tool-roles › The role registry decides which tools an agent sees and may call › the record fails | covered | apps.mcp-server.tests.test_roles_registry::test_C_97f1af1f_refusal_survives_a_failed_record (passed, zero_value); apps.mcp-server.tests.test_service_publishing_tools::test_C_97f1af1f_a_failed_audit_write_still_refuses (passed, pre_satisfied) | - | 0.94 |
| C-86385a34 | agent-service-tools › A refused publisher tool call is recorded in the caller's audit chain — feedback FB-001 › A refused publisher tool call is recorded in the caller's audit chain | covered | apps.mcp-server.tests.test_audit_denied_role::test_C_86385a34_a_refused_mcp_call_is_recorded_in_the_tenant_chain (passed, red_assertion); apps.mcp-server.tests.test_audit_denied_role::test_C_86385a34_a_refused_rest_call_is_recorded_in_the_tenant_chain (passed, red_assertion) | - | 0.92 |

## Evidence

### Needs attention

- diff coverage not measured: coverage.py is not importable in the project environment

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `apps/mcp-server/src/mcp_server/admin_api_client.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/auth/agent_key.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/main.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/policy/roles.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/jsonrpc.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/service_publishing.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/tests/test_audit_denied_role.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_roles_registry.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_service_publishing_tools.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_service_tools_contract.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_tools_list_trim.py` |  | relevant | named in the spec |
| `docs/architecture/contracts/mcp/tools.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-1/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-1/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-1/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-1/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-2/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-2/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-2/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-2/specs/agent-service-tools/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools-fix-2/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-1/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-1/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-1/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-2/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-2/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-2/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-3/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/evidence/round-3/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/ledger/r-20261202T2203Z-13e5.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/ledger/r-20261203T0028Z-0a68.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/.l4/ledger/r-20261203T0235Z-cebe.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/feedback.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-tools/verification.md` |  | none | exempt: harness, spec or documentation path |

### Changed functions

Diff coverage not measured: coverage.py is not importable in the project environment

### Tests

3131 of 3185 passed, 0 failed, 0 errored, 54 skipped.
20 of 20 new tests passed.
Skipped in files the unit did not touch: `apps.mcp-server.tests.test_bootstrap::test_integration_bootstrap_unauthenticated`, `apps.mcp-server.tests.test_bootstrap::test_integration_discover_without_auth_is_401`, `apps.mcp-server.tests.test_describe_service::test_integration_describe_service_returns_new_fields`, `apps.mcp-server.tests.test_request_token::test_integration_slug_resolves_to_permission_not_found`, `apps.mcp-server.tests.test_request_token::test_integration_unknown_slug_returns_404_error_shape`, `github.com/mintkey/mintkey/packages/go/auditq::TestCompactionTimerTrigger`, `github.com/mintkey/mintkey/services/broker/internal/api/resolve::TestConstantTimeTiming`, `tests.acceptance.test_admin_ui_boot::test_login_page_returns_200`, `tests.acceptance.test_admin_ui_boot::test_login_with_bootstrap_credentials`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/agents/actions/list]`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/services/actions/list]`, `tests.acceptance.test_agent_wire_id_handling::test_get_agent_and_permissions_wire_id_end_to_end`, `tests.acceptance.test_agent_wire_id_handling::test_post_returned_id_round_trips`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_get_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_grant_permission_wire_svc_no_constraints`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_list_api_keys_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_revoke_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_rotate_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_chain::test_create_api_key_with_wire_form_agent_id_a1`, `tests.acceptance.test_api_keys_and_permissions_chain::test_end_to_end_chain`, `tests.acceptance.test_api_keys_and_permissions_chain::test_tenant_permissions_list_returns_grants_a2`, `tests.acceptance.test_async_audit_emission::test_aud_mismatch_rejected_event_emitted_in_strict_mode`, `tests.acceptance.test_async_audit_emission::test_hash_chain_validates_after_async_appends`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_actor_id_non_null`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_event_appears_after_proxy_call`, `tests.acceptance.test_async_audit_emission::test_token_issued_event_appears_after_jwt_issue`, `tests.acceptance.test_budget_config_propagation::test_e2e_config_update_propagation`, `tests.acceptance.test_budget_enforcement::test_e2e_budget_ceiling_5_calls_then_429`, `tests.acceptance.test_budget_manual_reset::test_e2e_manual_reset_allows_next_call`, `tests.acceptance.test_budget_period_rollover::test_e2e_period_rollover_new_counter_created`, `tests.acceptance.test_classical_key::test_classical_key_full_flow`, `tests.acceptance.test_data_plane_resilience::test_expired_jwt_rejected_by_proxy`, `tests.acceptance.test_data_plane_resilience::test_revoked_agent_cannot_issue_jwt`, `tests.acceptance.test_data_plane_resilience::test_vault_down_returns_502_no_cred_leak`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_jwt_rejected`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_strict_mode_rejects_with_403`, `tests.acceptance.test_data_plane_smoke::test_broker_smoke`, `tests.acceptance.test_data_plane_smoke::test_kong_smoke`, `tests.acceptance.test_data_plane_smoke::test_proxy_plugin_smoke`, `tests.acceptance.test_data_plane_smoke::test_vault_adapter_smoke`, `tests.acceptance.test_golden_path::test_ws10_list_versions_end_to_end`, `tests.acceptance.test_golden_path::test_ws8_golden_path_agent_to_upstream`, `tests.acceptance.test_golden_path::test_ws9_vault_grpc_end_to_end`, `tests.acceptance.test_mcp_auth_chain::test_mcp_auth_chain_end_to_end`, `tests.acceptance.test_observability::test_audit_chain_valid`, `tests.acceptance.test_observability::test_prometheus_targets_all_up`, `tests.acceptance.test_ops_hardening::test_cadvisor_returns_metrics`, `tests.acceptance.test_ops_hardening::test_prometheus_alert_rules_loaded`, `tests.acceptance.test_services_uuid_derivation::test_create_api_key_with_svc_wire_form_post_r12`, `tests.acceptance.test_services_uuid_derivation::test_create_service_uuid_derivation_probe`, `tests.acceptance.test_test_service_body_parsing::test_test_service_default_body_no_5xx`, `tests.acceptance.test_test_service_body_parsing::test_test_service_path_with_leading_slash`, `tests.acceptance.test_test_service_body_parsing::test_test_service_unsupported_method_returns_422`, `tests.acceptance.test_test_service_body_parsing::test_test_service_with_health_path_returns_ok`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-bb36f149 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-05228945 | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-8c9c559b | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-01e2aba7 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-fe23d416 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-9af8d1c4 | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-08af5473 | ok | 0.900 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-d5bfd0f4 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-97f1af1f | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-86385a34 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-bb36f149 | agent-service-tools › The publisher tools reach admin-api with the caller's key › the list and the call follow the role | pass | pass | the judge passed it and a discriminating test passes |
| C-05228945 | agent-service-tools › The publisher tools reach admin-api with the caller's key › a publisher call is forwarded | pass | pass | the judge passed it and a discriminating test passes |
| C-8c9c559b | agent-service-tools › The publisher tools reach admin-api with the caller's key › the key forms and a detail that never echoes a value | pass | pass | the judge passed it and a discriminating test passes |
| C-01e2aba7 | agent-service-tools › The publisher tools reach admin-api with the caller's key › bad arguments and failures | pass | pass | the judge passed it and a discriminating test passes |
| C-fe23d416 | agent-service-tools › The publisher tools reach admin-api with the caller's key › a request without an agent key | pass | pass | the judge passed it and a discriminating test passes |
| C-9af8d1c4 | agent-service-tools › The contract lists the four tools › the contract lists the tools | pass | pass | the judge passed it and a discriminating test passes |
| C-08af5473 | agent-tool-roles › The role registry decides which tools an agent sees and may call › the sets | pass | pass | the judge passed it and a discriminating test passes |
| C-d5bfd0f4 | agent-tool-roles › The role registry decides which tools an agent sees and may call › allowed, refused and unknown | pass | pass | the judge passed it and a discriminating test passes |
| C-97f1af1f | agent-tool-roles › The role registry decides which tools an agent sees and may call › the record fails | pass | pass | the judge passed it and a discriminating test passes |
| C-86385a34 | agent-service-tools › A refused publisher tool call is recorded in the caller's audit chain — feedback FB-001 › A refused publisher tool call is recorded in the caller's audit chain | pass | pass | the judge passed it and a discriminating test passes |

## Findings

- [minor, judge] task agent-service-tools-fix-1/1.1: removal of agent-tmp/redsrc not visible in diff: The implementer says suppressions were removed by deleting agent-tmp/redsrc, but the diff shows no such deletion, so the task cannot be confirmed.
- [minor, judge] Non-object upstream JSON relayed as {} (spec gap) (criterion C-01e2aba7): _forward replaces a non-dict JSON body with {} while keeping the status.

## Feedback

- FB-001: addressed at b74e90b620: roles.py enforce_tool_role calls set_tenant_context(session, tenant_id) before audit_emit with actor_id/target_id=agent UUID, target_type="agent", payload agent_id as db_uuid_to_wire wire id; test_audit_denied_role.py asserts these, the tenant set_config statement, and schema fields for both REST...

## New tests (red then green, `task.red_ok` in the ledger)

- `apps.mcp-server.tests.test_audit_denied_role::test_C_86385a34_a_refused_mcp_call_is_recorded_in_the_tenant_chain` (task 1.1): passed
- `apps.mcp-server.tests.test_audit_denied_role::test_C_86385a34_a_refused_rest_call_is_recorded_in_the_tenant_chain` (task 1.1): passed
- `apps.mcp-server.tests.test_roles_registry::test_C_08af5473_sets_hold_the_consumer_and_publisher_names` (task 1.1): passed
- `apps.mcp-server.tests.test_roles_registry::test_C_97f1af1f_refusal_survives_a_failed_record` (task 1.1): passed
- `apps.mcp-server.tests.test_roles_registry::test_C_d5bfd0f4_allowed_refused_and_unknown` (task 1.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_a_safe_id_is_forwarded` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_bad_arguments_answer_422_without_forwarding` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_01e2aba7_failures_map_to_the_relayed_status_or_502` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_05228945_a_publisher_call_is_forwarded` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_08af5473_the_two_sets_name_consumer_and_publisher_tools` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_a_detail_never_echoes_a_value` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_agent_request_sends_the_bearer_key` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_8c9c559b_both_key_forms_forward_the_caller_key` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_97f1af1f_a_failed_audit_write_still_refuses` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_a_consumer_call_is_refused` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_bb36f149_tools_list_follows_the_role` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_d5bfd0f4_publisher_is_allowed_and_consumer_is_refused` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_C_fe23d416_rest_without_an_agent_key_answers_401` (task 2.1): passed
- `apps.mcp-server.tests.test_service_publishing_tools::test_agent_key_from_request_reads_bearer_then_x_api_key` (task 2.1): passed
- `apps.mcp-server.tests.test_service_tools_contract::test_C_9af8d1c4_contract_lists_the_four_publisher_tools` (task 3.1): passed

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
