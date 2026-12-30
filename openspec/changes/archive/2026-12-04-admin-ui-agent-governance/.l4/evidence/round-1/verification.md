# Verification: openspec:admin-ui-agent-governance: PASS (round 1)

traceability: 24/24 criteria covered by a discriminating test

- Base: `a0ae3116afde4953dc3151194bb272a4c1264905`
- Head: `c7c0958de34a72e43a62936e6fb0fb7ed4096da6`
- Implementer profiles: deepseek
- Judge: claude-judge (claude-sonnet-5-5), 2 call(s), judged in 2 parts, prompt sha256 `1e43e5d0874e7061d6558c5b28b9abf3a4f8a14530dc189f28a28fce7d1e765c`
  - part 1: 18 file(s), 113665 characters, profile claude-judge, reply valid
  - part 2: 5 file(s), 39106 characters, profile claude-judge, reply valid
- Judge replies of claude-judge (this unit, all rounds): valid 2, repaired 0, retried 0, discarded 0; this round: valid
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared)
- Cost: $1.9973

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 0.4 | base staging@a0ae3116af contained |
| 1 | integrity | ok | 490.7 | 11 sub-checks; scope: 27 changed file(s) |
| 2 | build | ok | 106.5 |  |
| 3 | tests | ok | 197.0 |  |
| 4 | traceability | ok | 0.3 | 24/24 criteria covered |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | ok | 0.0 | not measured: diff coverage measures python only; changed code outside it: apps/admin-ui/src/components/actions/PayloadActionForm.tsx, apps/admin-ui/src/components/index.ts, apps/admin-ui/src/components/properties/GrantExpiryBadge.tsx, apps/admin-ui/src/components/sections/AgentGovernancePanel.tsx, ... |
| 8 | s1 judge | ok | 1.6 | 24/24 criteria judged by jev |
| 9 | judge | ok | 28.2 | 2 call(s) |
| 10 | aggregation | ok | 0.0 | PASS |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --directory apps/admin-api` | .l4-out/gates/r-20261203T2347Z-68e3/226-setup.log |
| setup | pass | `uv sync --frozen --directory packages/python/mintkey-models` | .l4-out/gates/r-20261203T2347Z-68e3/227-setup.log |
| setup | pass | `uv sync --frozen --directory apps/mcp-server` | .l4-out/gates/r-20261203T2347Z-68e3/228-setup.log |
| setup | pass | `sh .l4/gates/setup-go.sh` | .l4-out/gates/r-20261203T2347Z-68e3/229-setup.log |
| setup | pass | `pnpm --dir apps/admin-ui install --frozen-lockfile` | .l4-out/gates/r-20261203T2347Z-68e3/230-setup.log |
| lint | pass | `uv run --frozen --directory apps/admin-api ruff check src/` | .l4-out/gates/r-20261203T2347Z-68e3/231-lint.log |
| lint | pass | `uv run --frozen --directory packages/python/mintkey-models ruff check mintkey_models/` | .l4-out/gates/r-20261203T2347Z-68e3/232-lint.log |
| lint | pass | `uv run --frozen --directory apps/mcp-server ruff check src/` | .l4-out/gates/r-20261203T2347Z-68e3/233-lint.log |
| lint | pass | `sh .l4/gates/lint-go.sh` | .l4-out/gates/r-20261203T2347Z-68e3/234-lint.log |
| typecheck | pass | `uv run --frozen --directory apps/admin-api mypy --strict src/admin_api/` | .l4-out/gates/r-20261203T2347Z-68e3/235-typecheck.log |
| typecheck | pass | `uv run --frozen --directory packages/python/mintkey-models mypy --strict mintkey_models/` | .l4-out/gates/r-20261203T2347Z-68e3/236-typecheck.log |
| typecheck | pass | `pnpm --dir apps/admin-ui exec tsc --noEmit` | .l4-out/gates/r-20261203T2347Z-68e3/237-typecheck.log |
| test | pass | `sh .l4/gates/test.sh` | .l4-out/gates/r-20261203T2347Z-68e3/238-test.log |

## Files by part

- part 1: apps/admin-ui/src/resources/access-requests.ts (11319 characters)
- part 1: apps/admin-ui/tests/test_access_requests_resource.test.ts (14257 characters)
- part 1: apps/admin-ui/src/lib/agent-governance.ts (7699 characters)
- part 1: apps/admin-ui/tests/test_agent_governance_lib.test.ts (11883 characters)
- part 1: apps/admin-ui/src/components/sections/AgentGovernancePanel.tsx (7036 characters)
- part 1: apps/admin-ui/src/resources/agents.ts (8663 characters)
- part 1: apps/admin-ui/tests/test_agents_governance.test.ts (12205 characters)
- part 1: apps/admin-ui/src/resources/audit.ts (2795 characters)
- part 1: apps/admin-ui/tests/test_audit_governance.test.ts (4407 characters)
- part 1: apps/admin-ui/src/lib/governance-bff.ts (4364 characters)
- part 1: apps/admin-ui/tests/test_governance_bff.test.ts (8019 characters)
- part 1: apps/admin-ui/tests/test_governance_render_runner.test.ts (1294 characters)
- part 1: apps/admin-ui/tests/test_governance_wiring.test.ts (1684 characters)
- part 1: apps/admin-ui/tests/GovernanceComponents.render.test.tsx (9587 characters)
- part 1: apps/admin-ui/src/components/properties/GrantExpiryBadge.tsx (1205 characters)
- part 1: apps/admin-ui/src/components/index.ts (1196 characters)
- part 1: apps/admin-ui/src/index.ts (1366 characters)
- part 1: apps/admin-ui/src/components/actions/PayloadActionForm.tsx (4686 characters)
- part 2: apps/admin-ui/src/resources/permissions.ts (6183 characters)
- part 2: apps/admin-ui/tests/test_permissions_governance.test.ts (5903 characters)
- part 2: apps/admin-ui/src/resources/services.ts (7715 characters)
- part 2: apps/admin-ui/tests/test_services_governance.test.ts (14154 characters)
- part 2: openspec/changes/admin-ui-agent-governance/tasks.md (5151 characters)

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | skipped | no test file changed |
| red-green freeze | ok | 8 task(s): red and green compared |
| test path freeze | ok | 8 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | skipped | not checked: python only; changed files outside it: apps/admin-ui/src/components/actions/PayloadActionForm.tsx, apps/admin-ui/src/components/index.ts, apps/admin-ui/src/components/properties/GrantExpiryBadge.tsx, apps/admin-ui/src/components/sections/AgentGovernancePanel.tsx, apps/admin-ui/src/index... |
| tdd history | ok | 8 task(s); red tests passing at head: step 3 |
| python encoding | skipped | no Python file added or changed |
| pre-existing tests still pass | ok | 3243 of 3243 base tests pass on the unit's code with its 10 test and support files at the base (base: base worktree) |

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-5e27da77 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › roles, owners and credentials | covered | tests/test_agent_governance_lib.test.ts::agent-governance roles, owners and credentials — C-5e27da77 > C-5e27da77: normalizes roles, labels owners and describes services' credentials (passed, red_assertion) | - | 0.95 |
| C-433347d2 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › the expiry badge and the grantor | covered | tests/test_agent_governance_lib.test.ts::agent-governance expiry badge and grantor — C-433347d2 > C-433347d2: follows the server's expired flag and never the clock (passed, red_assertion) | - | 0.95 |
| C-95f6c158 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › lifetimes and decorated records | covered | tests/test_agent_governance_lib.test.ts::agent-governance lifetimes and decorated records — C-95f6c158 > C-95f6c158: formats lifetimes and adds the labels while keeping every original key (passed, red_assertion) | - | 0.95 |
| C-7ff344df | admin-ui-agent-governance › Pure helpers decide the labels and bodies › the transfer and decision bodies | covered | tests/test_agent_governance_lib.test.ts::agent-governance transfer and decision bodies — C-7ff344df > C-7ff344df: trims the transfer target and validates approve's lifetime and note (passed, red_assertion) | - | 0.94 |
| C-e7985fc2 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › error messages | covered | tests/test_agent_governance_lib.test.ts::agent-governance error messages — C-e7985fc2 > C-e7985fc2: maps the API's mintkey:code, then its title, then the fallback (passed, red_assertion) | - | 0.95 |
| C-d3c4fe3f | admin-ui-agent-governance › One server-side read gathers an agent's governance data › urls and headers | covered | tests/test_governance_bff.test.ts::governance BFF urls and headers — C-d3c4fe3f > C-d3c4fe3f: returns the five paths and builds each session header on its own (passed, red_assertion) | - | 0.95 |
| C-35b599cc | admin-ui-agent-governance › One server-side read gathers an agent's governance data › the summary and its partial failure | covered | tests/test_governance_bff.test.ts::governance BFF summary — C-35b599cc > C-35b599cc: keeps the other three lists when a read fails and a read throws (passed, red_assertion); tests/test_governance_bff.test.ts::governance BFF summary — C-35b599cc > C-35b599cc: puts each list in its section and reports... | - | 0.96 |
| C-cebdae69 | admin-ui-agent-governance › Generic components render the new views › the components are registered | covered | tests/test_governance_wiring.test.ts::governance components are registered — C-cebdae69 > C-cebdae69: registers PayloadActionForm, AgentGovernancePanel and GrantExpiryBadge (passed, red_assertion) | - | 0.81 |
| C-cf828ad1 | admin-ui-agent-governance › Generic components render the new views › the form posts what was typed | covered | tests/test_governance_render_runner.test.ts::PayloadActionForm posts what was typed — C-cf828ad1 > C-cf828ad1: posts the raw string values by field name and shows the notice (passed, red_assertion) | - | 0.96 |
| C-0bfed92b | admin-ui-agent-governance › Generic components render the new views › the form's call fails | covered | tests/test_governance_render_runner.test.ts::PayloadActionForm reports a failed call — C-0bfed92b > C-0bfed92b: shows the error notice and keeps the typed values (passed, red_assertion) | - | 0.96 |
| C-29247488 | admin-ui-agent-governance › Generic components render the new views › the panel and the badge | covered | tests/test_governance_render_runner.test.ts::AgentGovernancePanel and GrantExpiryBadge — C-29247488 > C-29247488: shows the summary rows, the expired grant badge and the error entry (passed, red_assertion) | - | 0.94 |
| C-72df5901 | admin-ui-agent-governance › Generic components render the new views › the summary cannot be loaded | covered | tests/test_governance_render_runner.test.ts::AgentGovernancePanel cannot load the summary — C-72df5901 > C-72df5901: shows the single failure line and no section when rejected or without a summary (passed, red_assertion) | - | 0.96 |
| C-e247119d | admin-ui-governance-views › Agents show and filter the role › the role is a column, a filter and not editable | covered | tests/test_agents_governance.test.ts::Agents show and filter the role — C-e247119d > C-e247119d: role is a column and a filter, is not editable, and forwards to admin-api (passed, red_assertion) | - | 0.95 |
| C-d37fd439 | admin-ui-governance-views › An operator changes an agent's role › promote and demote | covered | tests/test_agents_governance.test.ts::An operator changes an agent's role — C-d37fd439 > C-d37fd439: makeConsumer PATCHes only the consumer role and answers the success notice (passed, red_assertion); tests/test_agents_governance.test.ts::An operator changes an agent's role — C-d37fd439 > C-d37fd439... | - | 0.94 |
| C-30f98ad8 | admin-ui-governance-views › An operator changes an agent's role › visibility and refusal | covered | tests/test_agents_governance.test.ts::An operator changes an agent's role — C-30f98ad8 > C-30f98ad8: a refusal surfaces the server's title as an error notice (passed, red_assertion); tests/test_agents_governance.test.ts::An operator changes an agent's role — C-30f98ad8 > C-30f98ad8: makeConsumer is ... | - | 0.95 |
| C-6b3e48c6 | admin-ui-governance-views › The agent page shows ownership, grants and requests › the summary action | covered | tests/test_agents_governance.test.ts::The agent page shows ownership, grants and requests — C-6b3e48c6 > C-6b3e48c6: adds X-Platform-Admin for a platform admin (passed, red_assertion); tests/test_agents_governance.test.ts::The agent page shows ownership, grants and requests — C-6b3e48c6 > C-6b3e48c6... | - | 0.91 |
| C-b1136367 | admin-ui-governance-views › Services show their owner and credential, and an operator transfers them › owner and credential columns | covered | tests/test_services_governance.test.ts::Services show their owner and credential — C-b1136367 > C-b1136367: declares owner and credential and decorates each fetched record (passed, red_assertion); tests/test_services_governance.test.ts::Services show their owner and credential — C-b1136367 > C-b1136... | - | 0.95 |
| C-808b01c1 | admin-ui-governance-views › Services show their owner and credential, and an operator transfers them › transfer to an agent and back to operators | covered | tests/test_services_governance.test.ts::An operator transfers a service — C-808b01c1 > C-808b01c1: is visible for every service and shows the refusal in words (passed, red_assertion); tests/test_services_governance.test.ts::An operator transfers a service — C-808b01c1 > C-808b01c1: posts exactly the... | - | 0.93 |
| C-95bfb769 | admin-ui-governance-views › Permissions show the grantor and the expiry › the expired badge and the grantor | covered | tests/test_permissions_governance.test.ts::Permissions show the grantor and the expiry — C-95bfb769 > C-95bfb769: declares the grantor/expiry fields and decorates each fetched grant (passed, red_assertion) | - | 0.94 |
| C-f21ac360 | admin-ui-governance-views › Permissions show the grantor and the expiry › the filters reach admin-api | covered | tests/test_permissions_governance.test.ts::The permissions filters reach admin-api — C-f21ac360 > C-f21ac360: forwards grantor_agent_id and agent_id to admin-api (passed, red_assertion) | - | 0.96 |
| C-917c20bd | admin-ui-governance-views › Access requests have their own resource › configuration and registration | covered | tests/test_access_requests_resource.test.ts::Access requests have their own resource — C-917c20bd > C-917c20bd: declares the read-only resource, its columns, filters and status values (passed, red_assertion); tests/test_access_requests_resource.test.ts::Access requests have their own resource — C-91... | - | 0.89 |
| C-abfba307 | admin-ui-governance-views › An operator approves or denies a pending request › approve and deny | covered | tests/test_access_requests_resource.test.ts::An operator approves or denies a pending request — C-abfba307 > C-abfba307: approve posts the lifetime and note and shows the grant's expiry (passed, red_assertion); tests/test_access_requests_resource.test.ts::An operator approves or denies a pending req... | - | 0.96 |
| C-a4def356 | admin-ui-governance-views › An operator approves or denies a pending request › bad input, refusals and visibility | covered | tests/test_access_requests_resource.test.ts::Bad input and refusals on a pending request — C-a4def356 > C-a4def356: an invalid lifetime is refused without a call and a race surfaces the code (passed, red_assertion); tests/test_access_requests_resource.test.ts::Bad input and refusals on a pending req... | - | 0.95 |
| C-adf912be | admin-ui-governance-views › The audit filter knows the new events › the lists and the contract agree | covered | tests/test_audit_governance.test.ts::AuditResource — governance vocabulary agrees with the contract > C-adf912be: each new event type is listed exactly once, the old ones remain, and each is in the contract mapping (passed, red_assertion); tests/test_audit_governance.test.ts::AuditResource — governa... | - | 0.94 |

## Evidence

### Needs attention

Nothing needs attention.

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `apps/admin-ui/src/components/actions/PayloadActionForm.tsx` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/components/index.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/components/properties/GrantExpiryBadge.tsx` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/components/sections/AgentGovernancePanel.tsx` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/index.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/lib/agent-governance.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/lib/governance-bff.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/resources/access-requests.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/resources/agents.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/resources/audit.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/resources/permissions.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/src/resources/services.ts` | admin-ui | relevant | named in the spec |
| `apps/admin-ui/tests/GovernanceComponents.render.test.tsx` |  | relevant | new test file |
| `apps/admin-ui/tests/test_access_requests_resource.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_agent_governance_lib.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_agents_governance.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_audit_governance.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_governance_bff.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_governance_render_runner.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_governance_wiring.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_permissions_governance.test.ts` |  | relevant | new test file |
| `apps/admin-ui/tests/test_services_governance.test.ts` |  | relevant | new test file |
| `openspec/changes/admin-ui-agent-governance/.l4/ledger/r-20261203T2136Z-d5a6.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/admin-ui-agent-governance/.l4/ledger/r-20261203T2139Z-28d7.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/admin-ui-agent-governance/.l4/ledger/r-20261203T2347Z-68e3.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/admin-ui-agent-governance/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/admin-ui-agent-governance/tasks.md` |  | none | exempt: harness, spec or documentation path |

### Changed functions

Diff coverage not measured: diff coverage measures python only; changed code outside it: apps/admin-ui/src/components/actions/PayloadActionForm.tsx, apps/admin-ui/src/components/index.ts, apps/admin-ui/src/components/properties/GrantExpiryBadge.tsx, apps/admin-ui/src/components/sections/AgentGovernancePanel.tsx, apps/admin-ui/src/index.ts and 7 more

### Tests

3282 of 3336 passed, 0 failed, 0 errored, 54 skipped.
38 of 38 new tests passed.
Skipped in files the unit did not touch: `apps.mcp-server.tests.test_bootstrap::test_integration_bootstrap_unauthenticated`, `apps.mcp-server.tests.test_bootstrap::test_integration_discover_without_auth_is_401`, `apps.mcp-server.tests.test_describe_service::test_integration_describe_service_returns_new_fields`, `apps.mcp-server.tests.test_request_token::test_integration_slug_resolves_to_permission_not_found`, `apps.mcp-server.tests.test_request_token::test_integration_unknown_slug_returns_404_error_shape`, `github.com/mintkey/mintkey/packages/go/auditq::TestCompactionTimerTrigger`, `github.com/mintkey/mintkey/services/broker/internal/api/resolve::TestConstantTimeTiming`, `tests.acceptance.test_admin_ui_boot::test_login_page_returns_200`, `tests.acceptance.test_admin_ui_boot::test_login_with_bootstrap_credentials`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/agents/actions/list]`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/services/actions/list]`, `tests.acceptance.test_agent_wire_id_handling::test_get_agent_and_permissions_wire_id_end_to_end`, `tests.acceptance.test_agent_wire_id_handling::test_post_returned_id_round_trips`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_get_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_grant_permission_wire_svc_no_constraints`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_list_api_keys_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_revoke_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_rotate_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_chain::test_create_api_key_with_wire_form_agent_id_a1`, `tests.acceptance.test_api_keys_and_permissions_chain::test_end_to_end_chain`, `tests.acceptance.test_api_keys_and_permissions_chain::test_tenant_permissions_list_returns_grants_a2`, `tests.acceptance.test_async_audit_emission::test_aud_mismatch_rejected_event_emitted_in_strict_mode`, `tests.acceptance.test_async_audit_emission::test_hash_chain_validates_after_async_appends`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_actor_id_non_null`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_event_appears_after_proxy_call`, `tests.acceptance.test_async_audit_emission::test_token_issued_event_appears_after_jwt_issue`, `tests.acceptance.test_budget_config_propagation::test_e2e_config_update_propagation`, `tests.acceptance.test_budget_enforcement::test_e2e_budget_ceiling_5_calls_then_429`, `tests.acceptance.test_budget_manual_reset::test_e2e_manual_reset_allows_next_call`, `tests.acceptance.test_budget_period_rollover::test_e2e_period_rollover_new_counter_created`, `tests.acceptance.test_classical_key::test_classical_key_full_flow`, `tests.acceptance.test_data_plane_resilience::test_expired_jwt_rejected_by_proxy`, `tests.acceptance.test_data_plane_resilience::test_revoked_agent_cannot_issue_jwt`, `tests.acceptance.test_data_plane_resilience::test_vault_down_returns_502_no_cred_leak`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_jwt_rejected`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_strict_mode_rejects_with_403`, `tests.acceptance.test_data_plane_smoke::test_broker_smoke`, `tests.acceptance.test_data_plane_smoke::test_kong_smoke`, `tests.acceptance.test_data_plane_smoke::test_proxy_plugin_smoke`, `tests.acceptance.test_data_plane_smoke::test_vault_adapter_smoke`, `tests.acceptance.test_golden_path::test_ws10_list_versions_end_to_end`, `tests.acceptance.test_golden_path::test_ws8_golden_path_agent_to_upstream`, `tests.acceptance.test_golden_path::test_ws9_vault_grpc_end_to_end`, `tests.acceptance.test_mcp_auth_chain::test_mcp_auth_chain_end_to_end`, `tests.acceptance.test_observability::test_audit_chain_valid`, `tests.acceptance.test_observability::test_prometheus_targets_all_up`, `tests.acceptance.test_ops_hardening::test_cadvisor_returns_metrics`, `tests.acceptance.test_ops_hardening::test_prometheus_alert_rules_loaded`, `tests.acceptance.test_services_uuid_derivation::test_create_api_key_with_svc_wire_form_post_r12`, `tests.acceptance.test_services_uuid_derivation::test_create_service_uuid_derivation_probe`, `tests.acceptance.test_test_service_body_parsing::test_test_service_default_body_no_5xx`, `tests.acceptance.test_test_service_body_parsing::test_test_service_path_with_leading_slash`, `tests.acceptance.test_test_service_body_parsing::test_test_service_unsupported_method_returns_422`, `tests.acceptance.test_test_service_body_parsing::test_test_service_with_health_path_returns_ok`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-5e27da77 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-433347d2 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-95f6c158 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-7ff344df | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e7985fc2 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-d3c4fe3f | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-35b599cc | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-cebdae69 | ok | 0.810 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-cf828ad1 | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-0bfed92b | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-29247488 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-72df5901 | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e247119d | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-d37fd439 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-30f98ad8 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-6b3e48c6 | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-b1136367 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-808b01c1 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-95bfb769 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-f21ac360 | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-917c20bd | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-abfba307 | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-a4def356 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-adf912be | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-5e27da77 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › roles, owners and credentials | pass | pass | the judge passed it and a discriminating test passes |
| C-433347d2 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › the expiry badge and the grantor | pass | pass | the judge passed it and a discriminating test passes |
| C-95f6c158 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › lifetimes and decorated records | pass | pass | the judge passed it and a discriminating test passes |
| C-7ff344df | admin-ui-agent-governance › Pure helpers decide the labels and bodies › the transfer and decision bodies | pass | pass | the judge passed it and a discriminating test passes |
| C-e7985fc2 | admin-ui-agent-governance › Pure helpers decide the labels and bodies › error messages | pass | pass | the judge passed it and a discriminating test passes |
| C-d3c4fe3f | admin-ui-agent-governance › One server-side read gathers an agent's governance data › urls and headers | pass | pass | the judge passed it and a discriminating test passes |
| C-35b599cc | admin-ui-agent-governance › One server-side read gathers an agent's governance data › the summary and its partial failure | pass | pass | the judge passed it and a discriminating test passes |
| C-cebdae69 | admin-ui-agent-governance › Generic components render the new views › the components are registered | pass | pass | the judge passed it and a discriminating test passes |
| C-cf828ad1 | admin-ui-agent-governance › Generic components render the new views › the form posts what was typed | pass | pass | the judge passed it and a discriminating test passes |
| C-0bfed92b | admin-ui-agent-governance › Generic components render the new views › the form's call fails | pass | pass | the judge passed it and a discriminating test passes |
| C-29247488 | admin-ui-agent-governance › Generic components render the new views › the panel and the badge | pass | pass | the judge passed it and a discriminating test passes |
| C-72df5901 | admin-ui-agent-governance › Generic components render the new views › the summary cannot be loaded | pass | pass | the judge passed it and a discriminating test passes |
| C-e247119d | admin-ui-governance-views › Agents show and filter the role › the role is a column, a filter and not editable | pass | pass | the judge passed it and a discriminating test passes |
| C-d37fd439 | admin-ui-governance-views › An operator changes an agent's role › promote and demote | pass | pass | the judge passed it and a discriminating test passes |
| C-30f98ad8 | admin-ui-governance-views › An operator changes an agent's role › visibility and refusal | pass | pass | the judge passed it and a discriminating test passes |
| C-6b3e48c6 | admin-ui-governance-views › The agent page shows ownership, grants and requests › the summary action | pass | pass | the judge passed it and a discriminating test passes |
| C-b1136367 | admin-ui-governance-views › Services show their owner and credential, and an operator transfers them › owner and credential columns | pass | pass | the judge passed it and a discriminating test passes |
| C-808b01c1 | admin-ui-governance-views › Services show their owner and credential, and an operator transfers them › transfer to an agent and back to operators | pass | pass | the judge passed it and a discriminating test passes |
| C-95bfb769 | admin-ui-governance-views › Permissions show the grantor and the expiry › the expired badge and the grantor | pass | pass | the judge passed it and a discriminating test passes |
| C-f21ac360 | admin-ui-governance-views › Permissions show the grantor and the expiry › the filters reach admin-api | pass | pass | the judge passed it and a discriminating test passes |
| C-917c20bd | admin-ui-governance-views › Access requests have their own resource › configuration and registration | pass | pass | the judge passed it and a discriminating test passes |
| C-abfba307 | admin-ui-governance-views › An operator approves or denies a pending request › approve and deny | pass | pass | the judge passed it and a discriminating test passes |
| C-a4def356 | admin-ui-governance-views › An operator approves or denies a pending request › bad input, refusals and visibility | pass | pass | the judge passed it and a discriminating test passes |
| C-adf912be | admin-ui-governance-views › The audit filter knows the new events › the lists and the contract agree | pass | pass | the judge passed it and a discriminating test passes |

## Findings

None.

## New tests (red then green, `task.red_ok` in the ledger)

- `tests/test_access_requests_resource.test.ts::Access requests have their own resource — C-917c20bd > C-917c20bd: declares the read-only resource, its columns, filters and status values` (task 6.1): passed
- `tests/test_access_requests_resource.test.ts::Access requests have their own resource — C-917c20bd > C-917c20bd: registers AccessRequestsResource right after PermissionsResource in index.ts` (task 6.1): passed
- `tests/test_access_requests_resource.test.ts::An operator approves or denies a pending request — C-abfba307 > C-abfba307: approve posts the lifetime and note and shows the grant's expiry` (task 6.1): passed
- `tests/test_access_requests_resource.test.ts::An operator approves or denies a pending request — C-abfba307 > C-abfba307: deny posts only the note and shows the denial notice` (task 6.1): passed
- `tests/test_access_requests_resource.test.ts::Bad input and refusals on a pending request — C-a4def356 > C-a4def356: an invalid lifetime is refused without a call and a race surfaces the code` (task 6.1): passed
- `tests/test_access_requests_resource.test.ts::Bad input and refusals on a pending request — C-a4def356 > C-a4def356: approve and deny are visible only while the request is pending` (task 6.1): passed
- `tests/test_agent_governance_lib.test.ts::agent-governance error messages — C-e7985fc2 > C-e7985fc2: maps the API's mintkey:code, then its title, then the fallback` (task 1.1): passed
- `tests/test_agent_governance_lib.test.ts::agent-governance expiry badge and grantor — C-433347d2 > C-433347d2: follows the server's expired flag and never the clock` (task 1.1): passed
- `tests/test_agent_governance_lib.test.ts::agent-governance lifetimes and decorated records — C-95f6c158 > C-95f6c158: formats lifetimes and adds the labels while keeping every original key` (task 1.1): passed
- `tests/test_agent_governance_lib.test.ts::agent-governance roles, owners and credentials — C-5e27da77 > C-5e27da77: normalizes roles, labels owners and describes services' credentials` (task 1.1): passed
- `tests/test_agent_governance_lib.test.ts::agent-governance transfer and decision bodies — C-7ff344df > C-7ff344df: trims the transfer target and validates approve's lifetime and note` (task 1.1): passed
- `tests/test_agents_governance.test.ts::Agents show and filter the role — C-e247119d > C-e247119d: role is a column and a filter, is not editable, and forwards to admin-api` (task 3.1): passed
- `tests/test_agents_governance.test.ts::An operator changes an agent's role — C-30f98ad8 > C-30f98ad8: a refusal surfaces the server's title as an error notice` (task 3.1): passed
- `tests/test_agents_governance.test.ts::An operator changes an agent's role — C-30f98ad8 > C-30f98ad8: makeConsumer is visible only for a publisher` (task 3.1): passed
- `tests/test_agents_governance.test.ts::An operator changes an agent's role — C-30f98ad8 > C-30f98ad8: makePublisher is visible only for an active consumer` (task 3.1): passed
- `tests/test_agents_governance.test.ts::An operator changes an agent's role — C-d37fd439 > C-d37fd439: makeConsumer PATCHes only the consumer role and answers the success notice` (task 3.1): passed
- `tests/test_agents_governance.test.ts::An operator changes an agent's role — C-d37fd439 > C-d37fd439: makePublisher PATCHes only the publisher role and answers the success notice` (task 3.1): passed
- `tests/test_agents_governance.test.ts::The agent page shows ownership, grants and requests — C-6b3e48c6 > C-6b3e48c6: adds X-Platform-Admin for a platform admin` (task 3.1): passed
- `tests/test_agents_governance.test.ts::The agent page shows ownership, grants and requests — C-6b3e48c6 > C-6b3e48c6: reads the five governance lists with the operator's cookie` (task 3.1): passed
- `tests/test_audit_governance.test.ts::AuditResource — governance vocabulary agrees with the contract > C-adf912be: each new event type is listed exactly once, the old ones remain, and each is in the co...` (task 7.1): passed
- `tests/test_audit_governance.test.ts::AuditResource — governance vocabulary agrees with the contract > C-adf912be: the access_request target type is listed exactly once and the old target types remain` (task 7.1): passed
- `tests/test_audit_governance.test.ts::AuditResource — governance vocabulary agrees with the contract > C-adf912be: the system actor type is listed exactly once and the old actor types remain` (task 7.1): passed
- `tests/test_governance_bff.test.ts::governance BFF summary — C-35b599cc > C-35b599cc: keeps the other three lists when a read fails and a read throws` (task 1.2): passed
- `tests/test_governance_bff.test.ts::governance BFF summary — C-35b599cc > C-35b599cc: puts each list in its section and reports no errors` (task 1.2): passed
- `tests/test_governance_bff.test.ts::governance BFF urls and headers — C-d3c4fe3f > C-d3c4fe3f: returns the five paths and builds each session header on its own` (task 1.2): passed
- `tests/test_governance_render_runner.test.ts::AgentGovernancePanel and GrantExpiryBadge — C-29247488 > C-29247488: shows the summary rows, the expired grant badge and the error entry` (task 2.1): passed
- `tests/test_governance_render_runner.test.ts::AgentGovernancePanel cannot load the summary — C-72df5901 > C-72df5901: shows the single failure line and no section when rejected or without a summary` (task 2.1): passed
- `tests/test_governance_render_runner.test.ts::PayloadActionForm posts what was typed — C-cf828ad1 > C-cf828ad1: posts the raw string values by field name and shows the notice` (task 2.1): passed
- `tests/test_governance_render_runner.test.ts::PayloadActionForm reports a failed call — C-0bfed92b > C-0bfed92b: shows the error notice and keeps the typed values` (task 2.1): passed
- `tests/test_governance_wiring.test.ts::governance components are registered — C-cebdae69 > C-cebdae69: registers PayloadActionForm, AgentGovernancePanel and GrantExpiryBadge` (task 2.1): passed
- `tests/test_permissions_governance.test.ts::Permissions show the grantor and the expiry — C-95bfb769 > C-95bfb769: declares the grantor/expiry fields and decorates each fetched grant` (task 5.1): passed
- `tests/test_permissions_governance.test.ts::The permissions filters reach admin-api — C-f21ac360 > C-f21ac360: forwards grantor_agent_id and agent_id to admin-api` (task 5.1): passed
- `tests/test_services_governance.test.ts::An operator transfers a service — C-808b01c1 > C-808b01c1: is visible for every service and shows the refusal in words` (task 4.1): passed
- `tests/test_services_governance.test.ts::An operator transfers a service — C-808b01c1 > C-808b01c1: posts exactly the trimmed agent id, then null for operators` (task 4.1): passed
- `tests/test_services_governance.test.ts::An operator transfers a service — C-808b01c1 > C-808b01c1: posts the typed owner, is visible on every service and reports a refusal` (task 4.1): passed
- `tests/test_services_governance.test.ts::Services show their owner and credential — C-b1136367 > C-b1136367: declares owner and credential and decorates each fetched record` (task 4.1): passed
- `tests/test_services_governance.test.ts::Services show their owner and credential — C-b1136367 > C-b1136367: forwards the owner_agent_id filter to admin-api` (task 4.1): passed
- `tests/test_services_governance.test.ts::Services show their owner and credential — C-b1136367 > C-b1136367: shows the owner and credential per service and keeps proxy_url` (task 4.1): passed

## Guard events

- guard.violation: apps/admin-ui/src/lib/agent-governance.ts
- guard.violation: apps/admin-ui/src/lib/governance-bff.ts
- guard.violation: apps/admin-ui/src/resources/access-requests.ts
