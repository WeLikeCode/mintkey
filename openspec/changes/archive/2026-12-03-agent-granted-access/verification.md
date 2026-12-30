# Verification: openspec:agent-granted-access: PASS (round 2)

traceability: 21/21 criteria covered by a discriminating test

- Base: `d2d02d8000d7f3e0beca4027f74aef13a41574c6`
- Head: `c2b72c5e1c80921ffd0eee6a20c0009dd013b498`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge (claude-sonnet-5-5), 2 call(s), judged in 2 parts, prompt sha256 `70aa110124c66843fec4cdd4015d52f6344b14bbfc0ca64b9d2e3c28d8d9f752`
  - part 1: 14 file(s), 115313 characters, profile claude-judge, reply valid
  - part 2: 6 file(s), 23006 characters, profile claude-judge, reply valid
- Judge replies of claude-judge (this unit, all rounds): valid 2, repaired 0, retried 0, discarded 0; this round: valid
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared), glm zhipu (declared), deepseek-free deepseek (declared)
- Cost: $1.9644

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 0.7 | base staging@d2d02d8000 contained |
| 1 | integrity | ok | 449.7 | 11 sub-checks; scope: 30 changed file(s) |
| 2 | build | ok | 105.4 |  |
| 3 | tests | ok | 176.4 |  |
| 4 | traceability | ok | 0.2 | 21/21 criteria covered |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | ok | 0.0 | diff coverage not measured: coverage.py is not importable in the project environment |
| 8 | s1 judge | ok | 1.1 | 20/21 criteria judged by jev; the state does not fit 450 tokens even without the excerpt |
| 9 | judge | ok | 50.8 | 2 call(s) |
| 10 | aggregation | ok | 0.0 | PASS |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --directory apps/admin-api` | .l4-out/gates/r-20261203T0817Z-867d/095-setup.log |
| setup | pass | `uv sync --frozen --directory packages/python/mintkey-models` | .l4-out/gates/r-20261203T0817Z-867d/096-setup.log |
| setup | pass | `uv sync --frozen --directory apps/mcp-server` | .l4-out/gates/r-20261203T0817Z-867d/097-setup.log |
| setup | pass | `sh .l4/gates/setup-go.sh` | .l4-out/gates/r-20261203T0817Z-867d/098-setup.log |
| setup | pass | `pnpm --dir apps/admin-ui install --frozen-lockfile` | .l4-out/gates/r-20261203T0817Z-867d/099-setup.log |
| lint | pass | `uv run --frozen --directory apps/admin-api ruff check src/` | .l4-out/gates/r-20261203T0817Z-867d/100-lint.log |
| lint | pass | `uv run --frozen --directory packages/python/mintkey-models ruff check mintkey_models/` | .l4-out/gates/r-20261203T0817Z-867d/101-lint.log |
| lint | pass | `uv run --frozen --directory apps/mcp-server ruff check src/` | .l4-out/gates/r-20261203T0817Z-867d/102-lint.log |
| lint | pass | `sh .l4/gates/lint-go.sh` | .l4-out/gates/r-20261203T0817Z-867d/103-lint.log |
| typecheck | pass | `uv run --frozen --directory apps/admin-api mypy --strict src/admin_api/` | .l4-out/gates/r-20261203T0817Z-867d/104-typecheck.log |
| typecheck | pass | `uv run --frozen --directory packages/python/mintkey-models mypy --strict mintkey_models/` | .l4-out/gates/r-20261203T0817Z-867d/105-typecheck.log |
| typecheck | pass | `pnpm --dir apps/admin-ui exec tsc --noEmit` | .l4-out/gates/r-20261203T0817Z-867d/106-typecheck.log |
| test | pass | `sh .l4/gates/test.sh` | .l4-out/gates/r-20261203T0817Z-867d/107-test.log |

## Files by part

- part 1: openspec/changes/agent-granted-access-fix-1/.openspec.yaml (334 characters)
- part 1: apps/mcp-server/src/mcp_server/tools/access_grants.py (6931 characters)
- part 1: apps/admin-api/src/admin_api/api/agent.py (698 characters)
- part 1: apps/mcp-server/src/mcp_server/tools/agent_forward.py (3216 characters)
- part 1: apps/mcp-server/tests/test_agent_forward.py (7753 characters)
- part 1: apps/admin-api/src/admin_api/api/agent_grants.py (10157 characters)
- part 1: apps/admin-api/src/admin_api/services/agent_grants.py (4780 characters)
- part 1: tests/unit/admin_api/test_agent_grants_create.py (27847 characters)
- part 1: tests/unit/admin_api/test_agent_grants_revoke_list.py (21295 characters)
- part 1: tests/unit/admin_api/test_agent_grants_service.py (9979 characters)
- part 1: apps/admin-api/src/admin_api/services/agent_publishing.py (1078 characters)
- part 1: apps/mcp-server/src/mcp_server/tools/jsonrpc.py (3296 characters)
- part 1: apps/mcp-server/tests/test_agent_grant_tools.py (16930 characters)
- part 1: apps/mcp-server/src/mcp_server/main.py (1019 characters)
- part 2: tests/unit/admin_api/test_agent_grants_isolation.py (12109 characters)
- part 2: openspec/changes/agent-granted-access-fix-1/proposal.md (997 characters)
- part 2: openspec/changes/agent-granted-access-fix-1/tasks.md (343 characters)
- part 2: openspec/changes/agent-granted-access/tasks.md (4340 characters)
- part 2: docs/architecture/contracts/mcp/tools.yaml (4142 characters)
- part 2: apps/mcp-server/tests/test_tools_list_trim.py (1075 characters)

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 7 test file(s) compared with the base; changed in place, named by the task text: apps.mcp-server.tests.test_tools_list_trim::test_tools_list_no_titles (named by the task text, plan:agent-governance@967cf45f903b09be) |
| red-green freeze | ok | 6 task(s): red and green compared |
| test path freeze | ok | 7 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | ok | 4 new suppression(s), 4 declared |
| tdd history | ok | 6 task(s); red tests passing at head: step 3 |
| python encoding | ok | 15 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | ok | 3130 of 3130 base tests pass on the unit's code with its 7 test and support files at the base (base: base worktree) |

Declared suppressions:
- tests/unit/admin_api/test_agent_grants_service.py:41 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_agent_grants_service.py:42 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_agent_grants_service.py:47 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_agent_grants_service.py:48 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-20d099a7 | agent-grant-tools › Shared helpers forward an agent tool call › guard and forward | covered | apps.mcp-server.tests.test_agent_forward::test_C_20d099a7_forward_relays_below_500_and_maps_failures_to_502 (passed, zero_value); apps.mcp-server.tests.test_agent_forward::test_C_20d099a7_forward_without_an_agent_key_answers_401 (passed, zero_value); apps.mcp-server.tests.test_agent_forward::test_C_... | - | 0.94 |
| C-e7b56cd1 | agent-grant-tools › Shared helpers forward an agent tool call › argument checks | covered | apps.mcp-server.tests.test_agent_forward::test_C_e7b56cd1_matches_pattern_accepts_only_a_clean_full_match (passed, zero_value) | - | 0.92 |
| C-e480d6c2 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › the list and the call follow the role | covered | apps.mcp-server.tests.test_agent_grant_tools::test_C_e480d6c2_a_consumer_call_is_refused (passed, red_assertion); apps.mcp-server.tests.test_agent_grant_tools::test_C_e480d6c2_tools_list_follows_the_role (passed, red_assertion) | - | 0.94 |
| C-35831e56 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › a publisher call is forwarded | covered | apps.mcp-server.tests.test_agent_grant_tools::test_C_35831e56_a_publisher_call_is_forwarded (passed, red_assertion) | - | 0.93 |
| C-0284dd9f | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › bad arguments and failures | covered | apps.mcp-server.tests.test_agent_grant_tools::test_C_0284dd9f_bad_arguments_answer_422_without_forwarding (passed, red_assertion); apps.mcp-server.tests.test_agent_grant_tools::test_C_0284dd9f_failures_map_to_the_relayed_status_or_502 (passed, red_assertion) | - | 0.94 |
| C-df445817 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › the contract lists the tools | covered | apps.mcp-server.tests.test_agent_grant_tools::test_C_df445817_contract_lists_the_grant_tools (passed, red_assertion) | - | 0.89 |
| C-a727770c | agent-granted-access › The grant routes are agent routes for publishers › the route table obeys the family rules | covered | tests.unit.admin_api.test_agent_grants_isolation::test_C_a727770c_grant_routes_follow_the_agent_family_rules (passed, red_assertion) | - | 0.92 |
| C-00830365 | agent-granted-access › The grant routes are agent routes for publishers › consumers and keyless calls are refused | covered | tests.unit.admin_api.test_agent_grants_isolation::test_C_00830365_consumer_is_refused_on_each_grant_route (passed, red_assertion); tests.unit.admin_api.test_agent_grants_isolation::test_C_00830365_keyless_request_is_refused (passed, red_assertion) | - | 0.94 |
| C-71d57180 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › decoding wire ids | covered | tests.unit.admin_api.test_agent_grants_service::test_C_71d57180_decode_wire_id_accepts_both_forms_and_refuses_the_rest (passed, zero_value) | - | 0.95 |
| C-adb593c3 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › grantee checks | covered | tests.unit.admin_api.test_agent_grants_service::test_C_adb593c3_require_grant_target_returns_active_and_refuses_others (passed, zero_value) | - | 0.92 |
| C-5af03f26 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › the view | covered | tests.unit.admin_api.test_agent_grants_service::test_C_5af03f26_grant_view_maps_a_record_and_a_list_row (passed, zero_value) | - | 0.89 |
| C-afe1faca | agent-granted-access › An owner gives time-boxed access › a grant is created | covered | tests.unit.admin_api.test_agent_grants_create::test_C_afe1faca_a_grant_is_created (passed, zero_value); tests.unit.admin_api.test_agent_grants_create::test_C_afe1faca_default_action_and_optional_constraints (passed, zero_value) | - | 0.91 |
| C-c5287d49 | agent-granted-access › An owner gives time-boxed access › the cap | covered | tests.unit.admin_api.test_agent_grants_create::test_C_c5287d49_the_cap_accepts_equal_and_refuses_one_more (passed, zero_value) | - | 0.96 |
| C-57dcb6d1 | agent-granted-access › An owner gives time-boxed access › an identical grant and a conflict | covered | tests.unit.admin_api.test_agent_grants_create::test_C_57dcb6d1_conflict_answers_409_and_writes_nothing (passed, zero_value); tests.unit.admin_api.test_agent_grants_create::test_C_57dcb6d1_identical_grant_answers_200_and_writes_nothing (passed, zero_value) | - | 0.94 |
| C-35549a2d | agent-granted-access › An owner gives time-boxed access › a live grant with another expiry, through the real write path | covered | tests.unit.admin_api.test_agent_grants_create::test_C_35549a2d_live_row_conflicts_then_no_row_creates (passed, zero_value) | - | 0.93 |
| C-7d6696f9 | agent-granted-access › An owner gives time-boxed access › not the owner | covered | tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[grant_only] (passed, zero_value); tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[operator_owned] (passed, zero_value); tests.unit.admin_api.test_agent_grants_creat... | - | 0.95 |
| C-1f75471b | agent-granted-access › An owner gives time-boxed access › refused bodies and grantees | covered | tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_missing_agent_id_is_a_refused_body (passed, zero_value); tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[bad_action] (passed, zero_value); tests.unit.admin_api.test_agent_grants_cre... | - | - |
| C-35dc2629 | agent-granted-access › An owner revokes any grant of its service › an owner revokes a grant | covered | tests.unit.admin_api.test_agent_grants_revoke_list::test_C_35dc2629_owner_revokes_a_grant[operator_granted] (passed, zero_value); tests.unit.admin_api.test_agent_grants_revoke_list::test_C_35dc2629_owner_revokes_a_grant[self_granted] (passed, zero_value) | - | 0.92 |
| C-c691951c | agent-granted-access › An owner revokes any grant of its service › not the owner, no grant, bad id | covered | tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[delete_grant_returns_none] (passed, zero_value); tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[grant_id_with_no_row] (passed, zero_value); tests.unit.... | - | 0.91 |
| C-dff6f10b | agent-granted-access › An owner lists the live grants of its service › the owner's list | covered | tests.unit.admin_api.test_agent_grants_revoke_list::test_C_dff6f10b_owner_lists_two_live_grants (passed, zero_value) | - | 0.92 |
| C-1a99ee83 | agent-granted-access › An owner lists the live grants of its service › not the owner, and no service | covered | tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[missing_service_id] (passed, zero_value); tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[operator_owned_service] (passed, zero_value); tests.un... | - | 0.88 |

## Evidence

### Needs attention

- diff coverage not measured: coverage.py is not importable in the project environment

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `apps/admin-api/src/admin_api/api/agent.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/agent_grants.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/services/agent_grants.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/services/agent_publishing.py` | admin-api | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/main.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/access_grants.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/agent_forward.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/jsonrpc.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/tests/test_agent_forward.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_agent_grant_tools.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_tools_list_trim.py` |  | relevant | named in the spec |
| `docs/architecture/contracts/mcp/tools.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access-fix-1/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access-fix-1/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access-fix-1/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access-fix-1/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/evidence/round-1/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/evidence/round-1/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/evidence/round-1/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/ledger/r-20261203T0322Z-04ba.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/ledger/r-20261203T0326Z-0fbb.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/ledger/r-20261203T0552Z-eff6.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/.l4/ledger/r-20261203T0817Z-867d.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-granted-access/verification.md` |  | none | exempt: harness, spec or documentation path |
| `tests/unit/admin_api/test_agent_grants_create.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_grants_isolation.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_grants_revoke_list.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_grants_service.py` |  | relevant | new test file |

### Changed functions

Diff coverage not measured: coverage.py is not importable in the project environment

### Tests

3183 of 3237 passed, 0 failed, 0 errored, 54 skipped.
52 of 52 new tests passed.
Skipped in files the unit did not touch: `apps.mcp-server.tests.test_bootstrap::test_integration_bootstrap_unauthenticated`, `apps.mcp-server.tests.test_bootstrap::test_integration_discover_without_auth_is_401`, `apps.mcp-server.tests.test_describe_service::test_integration_describe_service_returns_new_fields`, `apps.mcp-server.tests.test_request_token::test_integration_slug_resolves_to_permission_not_found`, `apps.mcp-server.tests.test_request_token::test_integration_unknown_slug_returns_404_error_shape`, `github.com/mintkey/mintkey/packages/go/auditq::TestCompactionTimerTrigger`, `github.com/mintkey/mintkey/services/broker/internal/api/resolve::TestConstantTimeTiming`, `tests.acceptance.test_admin_ui_boot::test_login_page_returns_200`, `tests.acceptance.test_admin_ui_boot::test_login_with_bootstrap_credentials`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/agents/actions/list]`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/services/actions/list]`, `tests.acceptance.test_agent_wire_id_handling::test_get_agent_and_permissions_wire_id_end_to_end`, `tests.acceptance.test_agent_wire_id_handling::test_post_returned_id_round_trips`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_get_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_grant_permission_wire_svc_no_constraints`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_list_api_keys_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_revoke_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_rotate_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_chain::test_create_api_key_with_wire_form_agent_id_a1`, `tests.acceptance.test_api_keys_and_permissions_chain::test_end_to_end_chain`, `tests.acceptance.test_api_keys_and_permissions_chain::test_tenant_permissions_list_returns_grants_a2`, `tests.acceptance.test_async_audit_emission::test_aud_mismatch_rejected_event_emitted_in_strict_mode`, `tests.acceptance.test_async_audit_emission::test_hash_chain_validates_after_async_appends`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_actor_id_non_null`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_event_appears_after_proxy_call`, `tests.acceptance.test_async_audit_emission::test_token_issued_event_appears_after_jwt_issue`, `tests.acceptance.test_budget_config_propagation::test_e2e_config_update_propagation`, `tests.acceptance.test_budget_enforcement::test_e2e_budget_ceiling_5_calls_then_429`, `tests.acceptance.test_budget_manual_reset::test_e2e_manual_reset_allows_next_call`, `tests.acceptance.test_budget_period_rollover::test_e2e_period_rollover_new_counter_created`, `tests.acceptance.test_classical_key::test_classical_key_full_flow`, `tests.acceptance.test_data_plane_resilience::test_expired_jwt_rejected_by_proxy`, `tests.acceptance.test_data_plane_resilience::test_revoked_agent_cannot_issue_jwt`, `tests.acceptance.test_data_plane_resilience::test_vault_down_returns_502_no_cred_leak`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_jwt_rejected`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_strict_mode_rejects_with_403`, `tests.acceptance.test_data_plane_smoke::test_broker_smoke`, `tests.acceptance.test_data_plane_smoke::test_kong_smoke`, `tests.acceptance.test_data_plane_smoke::test_proxy_plugin_smoke`, `tests.acceptance.test_data_plane_smoke::test_vault_adapter_smoke`, `tests.acceptance.test_golden_path::test_ws10_list_versions_end_to_end`, `tests.acceptance.test_golden_path::test_ws8_golden_path_agent_to_upstream`, `tests.acceptance.test_golden_path::test_ws9_vault_grpc_end_to_end`, `tests.acceptance.test_mcp_auth_chain::test_mcp_auth_chain_end_to_end`, `tests.acceptance.test_observability::test_audit_chain_valid`, `tests.acceptance.test_observability::test_prometheus_targets_all_up`, `tests.acceptance.test_ops_hardening::test_cadvisor_returns_metrics`, `tests.acceptance.test_ops_hardening::test_prometheus_alert_rules_loaded`, `tests.acceptance.test_services_uuid_derivation::test_create_api_key_with_svc_wire_form_post_r12`, `tests.acceptance.test_services_uuid_derivation::test_create_service_uuid_derivation_probe`, `tests.acceptance.test_test_service_body_parsing::test_test_service_default_body_no_5xx`, `tests.acceptance.test_test_service_body_parsing::test_test_service_path_with_leading_slash`, `tests.acceptance.test_test_service_body_parsing::test_test_service_unsupported_method_returns_422`, `tests.acceptance.test_test_service_body_parsing::test_test_service_with_health_path_returns_ok`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-20d099a7 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e7b56cd1 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e480d6c2 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-35831e56 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-0284dd9f | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-df445817 | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-a727770c | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-00830365 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-71d57180 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-adb593c3 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-5af03f26 | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-afe1faca | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-c5287d49 | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-57dcb6d1 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-35549a2d | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-7d6696f9 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-1f75471b | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-35dc2629 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-c691951c | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-dff6f10b | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-1a99ee83 | ok | 0.880 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-20d099a7 | agent-grant-tools › Shared helpers forward an agent tool call › guard and forward | pass | pass | the judge passed it and a discriminating test passes |
| C-e7b56cd1 | agent-grant-tools › Shared helpers forward an agent tool call › argument checks | pass | pass | the judge passed it and a discriminating test passes |
| C-e480d6c2 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › the list and the call follow the role | pass | pass | the judge passed it and a discriminating test passes |
| C-35831e56 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › a publisher call is forwarded | pass | pass | the judge passed it and a discriminating test passes |
| C-0284dd9f | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › bad arguments and failures | pass | pass | the judge passed it and a discriminating test passes |
| C-df445817 | agent-grant-tools › The publisher grant tools reach the routes with the caller's key › the contract lists the tools | pass | pass | the judge passed it and a discriminating test passes |
| C-a727770c | agent-granted-access › The grant routes are agent routes for publishers › the route table obeys the family rules | pass | pass | the judge passed it and a discriminating test passes |
| C-00830365 | agent-granted-access › The grant routes are agent routes for publishers › consumers and keyless calls are refused | pass | pass | the judge passed it and a discriminating test passes |
| C-71d57180 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › decoding wire ids | pass | pass | the judge passed it and a discriminating test passes |
| C-adb593c3 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › grantee checks | pass | pass | the judge passed it and a discriminating test passes |
| C-5af03f26 | agent-granted-access › Wire ids, the grantee and the grant view have one implementation › the view | pass | pass | the judge passed it and a discriminating test passes |
| C-afe1faca | agent-granted-access › An owner gives time-boxed access › a grant is created | pass | pass | the judge passed it and a discriminating test passes |
| C-c5287d49 | agent-granted-access › An owner gives time-boxed access › the cap | pass | pass | the judge passed it and a discriminating test passes |
| C-57dcb6d1 | agent-granted-access › An owner gives time-boxed access › an identical grant and a conflict | pass | pass | the judge passed it and a discriminating test passes |
| C-35549a2d | agent-granted-access › An owner gives time-boxed access › a live grant with another expiry, through the real write path | pass | pass | the judge passed it and a discriminating test passes |
| C-7d6696f9 | agent-granted-access › An owner gives time-boxed access › not the owner | pass | pass | the judge passed it and a discriminating test passes |
| C-1f75471b | agent-granted-access › An owner gives time-boxed access › refused bodies and grantees | pass | pass | the judge passed it and a discriminating test passes |
| C-35dc2629 | agent-granted-access › An owner revokes any grant of its service › an owner revokes a grant | pass | pass | the judge passed it and a discriminating test passes |
| C-c691951c | agent-granted-access › An owner revokes any grant of its service › not the owner, no grant, bad id | pass | pass | the judge passed it and a discriminating test passes |
| C-dff6f10b | agent-granted-access › An owner lists the live grants of its service › the owner's list | pass | pass | the judge passed it and a discriminating test passes |
| C-1a99ee83 | agent-granted-access › An owner lists the live grants of its service › not the owner, and no service | pass | pass | the judge passed it and a discriminating test passes |

## Findings

- [minor, judge] File-level ruff noqa E402 not declared: tests/unit/admin_api/test_agent_grants_create.py and test_agent_grants_revoke_list.py carry `# ruff: noqa: E402`. It is not in the declared suppression list. The four declared noqa comments in the service test could be replaced by the same file-level form or by restructuring.
- [minor, judge] Undeclared file-level ruff noqa in isolation test: test_agent_grants_isolation.py starts with `# ruff: noqa: E402`, a file-level suppression that is not in the declared suppression list. It hides E402 imports after sys.path setup, which looks legitimate but is undeclared.

## New tests (red then green, `task.red_ok` in the ledger)

- `apps.mcp-server.tests.test_agent_forward::test_C_20d099a7_forward_relays_below_500_and_maps_failures_to_502` (task 4.1): passed
- `apps.mcp-server.tests.test_agent_forward::test_C_20d099a7_forward_without_an_agent_key_answers_401` (task 4.1): passed
- `apps.mcp-server.tests.test_agent_forward::test_C_20d099a7_guard_checks_the_context_and_the_role` (task 4.1): passed
- `apps.mcp-server.tests.test_agent_forward::test_C_e7b56cd1_matches_pattern_accepts_only_a_clean_full_match` (task 4.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_0284dd9f_bad_arguments_answer_422_without_forwarding` (task 5.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_0284dd9f_failures_map_to_the_relayed_status_or_502` (task 5.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_35831e56_a_publisher_call_is_forwarded` (task 5.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_df445817_contract_lists_the_grant_tools` (task 5.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_e480d6c2_a_consumer_call_is_refused` (task 5.1): passed
- `apps.mcp-server.tests.test_agent_grant_tools::test_C_e480d6c2_tools_list_follows_the_role` (task 5.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_missing_agent_id_is_a_refused_body` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[bad_action]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[extra_granted_by]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[extra_tenant_id]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[ttl_above_max]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[ttl_below_min]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[ttl_boolean]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[ttl_text]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_body_answers_one_validation_body[unknown_constraint]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_grantee_writes_nothing[agent_xyz]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_grantee_writes_nothing[other_tenant]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_grantee_writes_nothing[revoked_agent]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_1f75471b_refused_grantee_writes_nothing[self]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_35549a2d_live_row_conflicts_then_no_row_creates` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_57dcb6d1_conflict_answers_409_and_writes_nothing` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_57dcb6d1_identical_grant_answers_200_and_writes_nothing` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[grant_only]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[operator_owned]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[other_agent]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[other_tenant]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_7d6696f9_not_the_owner_writes_nothing[unknown_slug]` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_afe1faca_a_grant_is_created` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_afe1faca_default_action_and_optional_constraints` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_create::test_C_c5287d49_the_cap_accepts_equal_and_refuses_one_more` (task 2.1): passed
- `tests.unit.admin_api.test_agent_grants_isolation::test_C_00830365_consumer_is_refused_on_each_grant_route` (task 3.1): passed
- `tests.unit.admin_api.test_agent_grants_isolation::test_C_00830365_keyless_request_is_refused` (task 3.1): passed
- `tests.unit.admin_api.test_agent_grants_isolation::test_C_a727770c_grant_routes_follow_the_agent_family_rules` (task 3.1): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[missing_service_id]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[operator_owned_service]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[other_agents_service]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_1a99ee83_list_refusals_run_no_grant_select[unknown_slug]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_35dc2629_owner_revokes_a_grant[operator_granted]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_35dc2629_owner_revokes_a_grant[self_granted]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[delete_grant_returns_none]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[grant_id_with_no_row]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[operator_owned_service]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[other_agents_service]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_c691951c_revoke_refusals_write_nothing[perm_xyz]` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_revoke_list::test_C_dff6f10b_owner_lists_two_live_grants` (task 2.2): passed
- `tests.unit.admin_api.test_agent_grants_service::test_C_5af03f26_grant_view_maps_a_record_and_a_list_row` (task 1.1): passed

## Guard events

- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_grants.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/access_grants.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/access_grants.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/access_grants.py
- guard.violation: apps/mcp-server/src/mcp_server/tools/access_grants.py
- guard.test_tamper: tests/unit/admin_api/test_agent_grants_service.py
