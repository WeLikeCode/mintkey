# Verification: openspec:agent-access-requests: PASS (round 3)

traceability: 37/37 criteria covered by a discriminating test

- Base: `472c7acf0520575a28a97d0101cd9f7b9d27e606`
- Head: `b8af4dc260e916bcb698578a34255cc34798da5d`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge (claude-sonnet-5-5), 5 call(s), judged in 4 parts and 1 follow-up, prompt sha256 `3dfcb97c46409e92a78682d005a478e3b1a05f2ccaf94e5e5f1544a198291c43`
  - part 1: 6 file(s), 81707 characters, profile claude-judge, reply valid
  - part 2: 3 file(s), 112457 characters, profile claude-judge, reply valid
  - part 3: 13 file(s), 108883 characters, profile claude-judge, reply valid
  - part 4: 8 file(s), 25067 characters, profile claude-judge, reply valid
  - follow-up 1: C-7b01b69f, C-0238ad7e, C-008c7d6f, C-589afffe, C-dc862764; files of parts 1, 3 and 4: 12 file(s), 76511 characters, profile claude-judge, reply valid
- Judge replies of claude-judge (this unit, all rounds): valid 5, repaired 0, retried 0, discarded 0; this round: valid
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared), glm zhipu (declared), deepseek-free deepseek (declared)
- Cost: $5.2307

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | reused | 0.0 | reused (round 2) |
| 1 | integrity | reused | 0.0 | reused (round 2) |
| 2 | build | reused | 0.0 | reused (round 2) |
| 3 | tests | reused | 0.0 | reused (round 2) |
| 4 | traceability | reused | 0.0 | reused (round 2) |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | reused | 0.0 | reused (round 2) |
| 8 | s1 judge | reused | 0.0 | reused (round 2) |
| 9 | judge | reused | 0.0 | reused (round 2) |
| 10 | aggregation | ok | 0.0 | PASS |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --directory apps/admin-api` | .l4-out/gates/r-20261203T2017Z-abdf/070-setup.log |
| setup | pass | `uv sync --frozen --directory packages/python/mintkey-models` | .l4-out/gates/r-20261203T2017Z-abdf/071-setup.log |
| setup | pass | `uv sync --frozen --directory apps/mcp-server` | .l4-out/gates/r-20261203T2017Z-abdf/072-setup.log |
| setup | pass | `sh .l4/gates/setup-go.sh` | .l4-out/gates/r-20261203T2017Z-abdf/073-setup.log |
| setup | pass | `pnpm --dir apps/admin-ui install --frozen-lockfile` | .l4-out/gates/r-20261203T2017Z-abdf/074-setup.log |
| lint | pass | `uv run --frozen --directory apps/admin-api ruff check src/` | .l4-out/gates/r-20261203T2017Z-abdf/075-lint.log |
| lint | pass | `uv run --frozen --directory packages/python/mintkey-models ruff check mintkey_models/` | .l4-out/gates/r-20261203T2017Z-abdf/076-lint.log |
| lint | pass | `uv run --frozen --directory apps/mcp-server ruff check src/` | .l4-out/gates/r-20261203T2017Z-abdf/077-lint.log |
| lint | pass | `sh .l4/gates/lint-go.sh` | .l4-out/gates/r-20261203T2017Z-abdf/078-lint.log |
| typecheck | pass | `uv run --frozen --directory apps/admin-api mypy --strict src/admin_api/` | .l4-out/gates/r-20261203T2017Z-abdf/079-typecheck.log |
| typecheck | pass | `uv run --frozen --directory packages/python/mintkey-models mypy --strict mintkey_models/` | .l4-out/gates/r-20261203T2017Z-abdf/080-typecheck.log |
| typecheck | pass | `pnpm --dir apps/admin-ui exec tsc --noEmit` | .l4-out/gates/r-20261203T2017Z-abdf/081-typecheck.log |
| test | pass | `sh .l4/gates/test.sh` | .l4-out/gates/r-20261203T2017Z-abdf/082-test.log |

## Files by part

- part 1: openspec/changes/agent-access-requests-fix-1/.openspec.yaml (337 characters)
- part 1: apps/admin-api/db/changelog/032-service-access-requests.yaml (7777 characters)
- part 1: apps/admin-api/src/admin_api/api/access_requests.py (9468 characters)
- part 1: apps/admin-api/src/admin_api/services/access_requests.py (30369 characters)
- part 1: apps/mcp-server/src/mcp_server/tools/access_requests.py (11691 characters)
- part 1: tests/unit/admin_api/test_access_requests_create.py (22065 characters)
- part 2: tests/unit/admin_api/test_access_requests_decide.py (48110 characters)
- part 2: tests/unit/admin_api/test_access_requests_decide_rules.py (47796 characters)
- part 2: tests/unit/admin_api/test_access_requests_operator_routes.py (16551 characters)
- part 3: tests/unit/admin_api/test_agent_access_requests_routes.py (26695 characters)
- part 3: apps/admin-api/src/admin_api/api/agent.py (734 characters)
- part 3: apps/admin-api/src/admin_api/api/agent_access_requests.py (11848 characters)
- part 3: docs/architecture/contracts/events/audit-event.schema.json (7467 characters)
- part 3: tests/unit/admin_api/test_audit_schema_access_requests.py (6316 characters)
- part 3: apps/admin-api/db/changelog/db.changelog-master.yaml (604 characters)
- part 3: packages/python/mintkey-models/mintkey_models/db.py (2468 characters)
- part 3: tests/unit/admin_api/test_access_requests_migration.py (22246 characters)
- part 3: apps/mcp-server/src/mcp_server/tools/jsonrpc.py (5374 characters)
- part 3: apps/mcp-server/tests/test_access_request_tools.py (21605 characters)
- part 3: apps/mcp-server/tests/test_jsonrpc.py (1547 characters)
- part 3: apps/admin-api/src/admin_api/main.py (928 characters)
- part 3: apps/mcp-server/src/mcp_server/main.py (1051 characters)
- part 4: tests/unit/admin_api/test_access_requests_isolation.py (10449 characters)
- part 4: tests/acceptance/openapi_snapshot.json (432 characters)
- part 4: openspec/changes/agent-access-requests-fix-1/proposal.md (1080 characters)
- part 4: tests/architecture/test_rls_coverage.py (560 characters)
- part 4: openspec/changes/agent-access-requests-fix-1/tasks.md (346 characters)
- part 4: openspec/changes/agent-access-requests/tasks.md (5895 characters)
- part 4: docs/architecture/contracts/mcp/tools.yaml (5645 characters)
- part 4: apps/mcp-server/tests/test_tools_list_trim.py (660 characters)

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 12 test file(s) compared with the base; 1 other test file(s) are checked by the run of pre-existing tests (+9 allowed, listed); changed in place, named by the task text: apps.mcp-server.tests.test_jsonrpc::test_tools_list_count_is_10 (named by the task text, plan:agent-governance@856dbf3522257172), ... |
| red-green freeze | ok | 8 task(s): red and green compared (+1 unfrozen by a delegate or an agent) |
| test path freeze | ok | 9 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | ok | 13 new suppression(s), 13 declared |
| tdd history | ok | 8 task(s); red tests passing at head: step 3 |
| python encoding | ok | 21 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | ok | 3182 of 3182 base tests pass on the unit's code with its 10 test and support files at the base (base: base worktree) |

Declared suppressions:
- tests/unit/admin_api/test_access_requests_create.py:52 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources.)
- tests/unit/admin_api/test_access_requests_create.py:53 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources.)
- tests/unit/admin_api/test_access_requests_create.py:59 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources.)
- tests/unit/admin_api/test_access_requests_decide.py:54 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_access_requests_decide.py:55 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_access_requests_decide.py:65 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_access_requests_decide.py:68 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_access_requests_decide.py:74 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api and mintkey-models sources; a fix chore may not edit )
- tests/unit/admin_api/test_access_requests_decide_rules.py:62 # noqa: E402 (declared: admin-api src and mintkey-models paths are put on sys.path before the imports, as in the sibling test files)
- tests/unit/admin_api/test_access_requests_decide_rules.py:63 # noqa: E402 (declared: admin-api src and mintkey-models paths are put on sys.path before the imports, as in the sibling test files)
- tests/unit/admin_api/test_access_requests_decide_rules.py:73 # noqa: E402 (declared: admin-api src and mintkey-models paths are put on sys.path before the imports, as in the sibling test files)
- tests/unit/admin_api/test_access_requests_decide_rules.py:76 # noqa: E402 (declared: admin-api src and mintkey-models paths are put on sys.path before the imports, as in the sibling test files)
- tests/unit/admin_api/test_access_requests_decide_rules.py:82 # noqa: E402 (declared: admin-api src and mintkey-models paths are put on sys.path before the imports, as in the sibling test files)

## Pre-existing tests changed with an allowance (L4-VER-031)

- apps/mcp-server/tests/test_jsonrpc.py::test_tools_list_tool_names changed (task 5.1: unfrozen by Q-008)
- tests/architecture/test_rls_coverage.py::test_all_tenant_scoped_tables_have_rls_policy changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_every_policy_has_platform_admin_escape changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_every_policy_references_current_tenant changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_mintkey_app_cannot_mutate_audit_events changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_mintkey_app_role_has_no_bypassrls changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_no_noop_rls_policies changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_platform_scoped_tables_have_no_rls changed (task 1.1: unfrozen by Q-004)
- tests/architecture/test_rls_coverage.py::test_rls_enabled_on_all_tenant_scoped_tables changed (task 1.1: unfrozen by Q-004)
- apps/mcp-server/tests/test_jsonrpc.py kept at head for the run (task 5.1: unfrozen by Q-008)
- tests/acceptance/openapi_snapshot.json kept at head for the run (task 4.3: unfrozen by Q-007)
- tests/architecture/test_rls_coverage.py kept at head for the run (task 1.1: unfrozen by Q-004)

## Tests unfrozen by a delegate or an agent (allowed, L4-IMP-002)

- apps/mcp-server/tests/test_jsonrpc.py (task 5.1, unfrozen by Q-008, Q-009 (agent))

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-fde7e570 | agent-access-request-routes › The agent request routes › the route table obeys the family rules | covered | tests.unit.admin_api.test_access_requests_isolation::test_C_fde7e570_agent_request_route_table_follows_the_family_rules (passed, pre_satisfied) | - | 0.88 |
| C-2a10a363 | agent-access-request-routes › The agent request routes › any agent asks, lists and cancels | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_2a10a363_any_agent_asks_lists_and_cancels (passed, zero_value) | - | 0.91 |
| C-61c1bf98 | agent-access-request-routes › The agent request routes › refused bodies and ids | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_61c1bf98_refused_bodies_and_ids (passed, zero_value) | - | 0.93 |
| C-57bef46c | agent-access-request-routes › The agent request routes › the service filter and the create reference | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_57bef46c_the_create_service_reference (passed, zero_value); tests.unit.admin_api.test_agent_access_requests_routes::test_C_57bef46c_the_incoming_service_filter (passed, zero_value) | - | 0.92 |
| C-1de391e7 | agent-access-request-routes › The agent request routes › publishers decide, consumers do not | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_1de391e7_consumers_are_refused_the_incoming_routes (passed, zero_value); tests.unit.admin_api.test_agent_access_requests_routes::test_C_1de391e7_publishers_list_and_decide (passed, zero_value) | - | 0.92 |
| C-9e455bd8 | agent-access-request-routes › The agent request routes › the decision ttl is checked | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_9e455bd8_the_decision_ttl_is_checked (passed, zero_value) | - | 0.95 |
| C-98555fc9 | agent-access-request-routes › The agent request routes › errors keep their code | covered | tests.unit.admin_api.test_agent_access_requests_routes::test_C_98555fc9_errors_keep_their_code (passed, zero_value) | - | 0.93 |
| C-dc1b1546 | agent-access-request-routes › The operator request routes › list and get | covered | tests.unit.admin_api.test_access_requests_operator_routes::test_C_dc1b1546_list_and_get (passed, red_assertion, inadequate) | - | 0.93 |
| C-6b5e907f | agent-access-request-routes › The operator request routes › approve and deny as an operator | covered | tests.unit.admin_api.test_access_requests_operator_routes::test_C_6b5e907f_approve_and_deny (passed, red_assertion) | - | 0.91 |
| C-0e6d573d | agent-access-request-routes › The operator request routes › no session, extra keys | covered | tests.unit.admin_api.test_access_requests_operator_routes::test_C_0e6d573d_no_session_and_extra_keys (passed, red_assertion) | - | 0.92 |
| C-ad633567 | agent-access-request-routes › The operator request routes › the router is registered once | covered | tests.unit.admin_api.test_access_requests_isolation::test_C_ad633567_operator_request_router_is_registered_once (passed, red_assertion) | - | 0.45 |
| C-e864c534 | agent-access-request-routes › The request tools reach the routes with the caller's key › the lists equal the registry | covered | apps.mcp-server.tests.test_access_request_tools::test_C_e864c534_tools_list_equals_the_registry (passed, red_assertion) | - | 0.94 |
| C-7b01b69f | agent-access-request-routes › The request tools reach the routes with the caller's key › roles | covered | apps.mcp-server.tests.test_access_request_tools::test_C_7b01b69f_consumer_is_refused_the_publisher_tools (passed, red_assertion) | - | 0.93 |
| C-0238ad7e | agent-access-request-routes › The request tools reach the routes with the caller's key › publisher calls are forwarded | covered | apps.mcp-server.tests.test_access_request_tools::test_C_0238ad7e_publisher_calls_are_forwarded (passed, red_assertion) | - | 0.92 |
| C-008c7d6f | agent-access-request-routes › The request tools reach the routes with the caller's key › bad arguments and failures | covered | apps.mcp-server.tests.test_access_request_tools::test_C_008c7d6f_bad_arguments_answer_422_without_forwarding (passed, red_assertion); apps.mcp-server.tests.test_access_request_tools::test_C_008c7d6f_failures_map_to_the_relayed_status_or_502 (passed, red_assertion) | - | 0.95 |
| C-00c1d2bc | agent-access-request-routes › The request tools reach the routes with the caller's key › the contract lists the tools | covered | apps.mcp-server.tests.test_access_request_tools::test_C_00c1d2bc_contract_lists_the_five_tools (passed, red_assertion) | - | 0.85 |
| C-589afffe | agent-access-requests › The schema stores access requests › the changelog creates the table | covered | tests.unit.admin_api.test_access_requests_migration::test_C_589afffe_changelog_creates_the_request_table (passed, red_assertion); tests.unit.admin_api.test_access_requests_migration::test_C_589afffe_changesets_are_named_and_roll_back (passed, red_assertion); tests.unit.admin_api.test_access_requests... | - | 0.89 |
| C-dc862764 | agent-access-requests › The schema stores access requests › the mirror and the RLS list know the table | covered | tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_acceptance_tests_pass_for_the_table (passed, red_assertion); tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_and_rls_list_know_the_table (passed, red_assertion); tests.unit.admin_api.test_access_r... | - | 0.86 |
| C-35009e1e | agent-access-requests › The audit contract lists the request events › the contract lists them | covered | tests.unit.admin_api.test_audit_schema_access_requests::test_C_35009e1e_definitions_pin_the_event_and_target (passed, red_assertion); tests.unit.admin_api.test_audit_schema_access_requests::test_C_35009e1e_events_are_mapped_and_in_one_of (passed, red_assertion); tests.unit.admin_api.test_audit_schem... | - | 0.80 |
| C-57f16681 | agent-access-requests › Pending requests end after 72 hours › overdue requests expire once | covered | tests.unit.admin_api.test_access_requests_create::test_C_57f16681_overdue_requests_expire_once (passed, zero_value) | - | 0.80 |
| C-cac43438 | agent-access-requests › Pending requests end after 72 hours › every function sweeps first | covered | tests.unit.admin_api.test_access_requests_decide::test_C_cac43438_every_function_sweeps_first (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_cac43438_all_rules_sweep_overdue_first (passed, zero_value) | - | 0.95 |
| C-063c5e76 | agent-access-requests › An agent asks for access to a service › a request is created | covered | tests.unit.admin_api.test_access_requests_create::test_C_063c5e76_a_request_is_created (passed, zero_value) | - | 0.93 |
| C-670260c1 | agent-access-requests › An agent asks for access to a service › a request by service id, and refusals in order | covered | tests.unit.admin_api.test_access_requests_create::test_C_670260c1_refusals_in_order_write_nothing (passed, zero_value); tests.unit.admin_api.test_access_requests_create::test_C_670260c1_request_by_service_id_inserts_with_null_reason (passed, zero_value) | - | 0.94 |
| C-843d961e | agent-access-requests › An agent asks for access to a service › the one-pending rule at the database | covered | tests.unit.admin_api.test_access_requests_create::test_C_843d961e_integrity_error_is_request_pending (passed, zero_value) | - | 0.94 |
| C-103eae67 | agent-access-requests › An agent asks for access to a service › the view | covered | tests.unit.admin_api.test_access_requests_create::test_C_103eae67_view_maps_deciders_and_nulls (passed, zero_value) | - | 0.93 |
| C-25c3364a | agent-access-requests › A requester cancels its own pending request › cancel, and what cannot be cancelled | covered | tests.unit.admin_api.test_access_requests_decide::test_C_25c3364a_cancel_updates_audits_and_refuses (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_25c3364a_cancel_flow_refuses_and_writes_once (passed, zero_value) | - | 0.92 |
| C-1a1c0993 | agent-access-requests › A requester cancels its own pending request › a cancel that loses the race | covered | tests.unit.admin_api.test_access_requests_decide::test_C_1a1c0993_cancel_that_loses_the_race (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_1a1c0993_cancel_racing_update_answers_not_pending (passed, zero_value) | - | 0.93 |
| C-4c7bb8be | agent-access-requests › The owner or an operator decides a request › ttl arithmetic and the decision ttl check | covered | tests.unit.admin_api.test_access_requests_decide::test_C_4c7bb8be_ttl_arithmetic_and_decision_ttl_check (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_4c7bb8be_ttl_bounds_and_decision_ttl_types (passed, zero_value) | - | 0.95 |
| C-e402a87e | agent-access-requests › The owner or an operator decides a request › the owner approves | covered | tests.unit.admin_api.test_access_requests_decide::test_C_e402a87e_owner_approval_writes_the_grant_and_events (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_e402a87e_owner_approval_grants_and_audits (passed, zero_value) | - | 0.95 |
| C-55d41a4c | agent-access-requests › The owner or an operator decides a request › an operator approves and the cap applies | covered | tests.unit.admin_api.test_access_requests_decide::test_C_55d41a4c_operator_approval_uses_the_cap_and_actor (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_55d41a4c_operator_approval_cap_and_anonymous_decider (passed, zero_value) | - | 0.94 |
| C-8601f2a5 | agent-access-requests › The owner or an operator decides a request › a denial | covered | tests.unit.admin_api.test_access_requests_decide::test_C_8601f2a5_denial_sets_the_row_and_event (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_8601f2a5_denial_records_note_without_grant (passed, zero_value) | - | 0.95 |
| C-36a05aee | agent-access-requests › The owner or an operator decides a request › who may decide, and when | covered | tests.unit.admin_api.test_access_requests_decide::test_C_36a05aee_who_may_decide_and_when (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_36a05aee_decider_authority_and_refusals (passed, zero_value) | - | 0.94 |
| C-12d05c45 | agent-access-requests › The owner or an operator decides a request › approval blocked | covered | tests.unit.admin_api.test_access_requests_decide::test_C_12d05c45_approval_blocked_leaves_the_request_pending (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_12d05c45_blocked_approvals_write_nothing (passed, zero_value) | - | 0.94 |
| C-34767b7a | agent-access-requests › The owner or an operator decides a request › a failing dependency does not leave half a decision | covered | tests.unit.admin_api.test_access_requests_decide::test_C_34767b7a_no_half_decision_and_no_commit (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_34767b7a_failed_dependency_leaves_no_half_decision (passed, zero_value) | - | 0.94 |
| C-e68e1b8e | agent-access-requests › The owner or an operator decides a request › an overdue request cannot be decided | covered | tests.unit.admin_api.test_access_requests_decide::test_C_e68e1b8e_overdue_request_cannot_be_decided (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_e68e1b8e_expired_request_refuses_decision (passed, zero_value) | - | 0.93 |
| C-8177bc0b | agent-access-requests › Requests are listed by their audience › get | covered | tests.unit.admin_api.test_access_requests_decide::test_C_8177bc0b_get_returns_the_view_or_not_found (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_8177bc0b_get_view_or_not_found (passed, zero_value) | - | 0.96 |
| C-b8bff753 | agent-access-requests › Requests are listed by their audience › filters reach the statement | covered | tests.unit.admin_api.test_access_requests_decide::test_C_b8bff753_filters_reach_the_statement (passed, zero_value); tests.unit.admin_api.test_access_requests_decide_rules::test_C_b8bff753_list_filters_bind_in_sql (passed, zero_value) | - | 0.91 |

## Evidence

### Needs attention

- diff coverage not measured: coverage.py is not importable in the project environment

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `apps/admin-api/db/changelog/032-service-access-requests.yaml` | admin-api | relevant | named in the spec |
| `apps/admin-api/db/changelog/db.changelog-master.yaml` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/access_requests.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/agent.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/agent_access_requests.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/main.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/services/access_requests.py` | admin-api | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/main.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/access_requests.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/src/mcp_server/tools/jsonrpc.py` | mcp-server | relevant | named in the spec |
| `apps/mcp-server/tests/test_access_request_tools.py` |  | relevant | new test file |
| `apps/mcp-server/tests/test_jsonrpc.py` |  | relevant | named in the spec |
| `apps/mcp-server/tests/test_tools_list_trim.py` |  | relevant | named in the spec |
| `docs/architecture/contracts/events/audit-event.schema.json` |  | none | exempt: harness, spec or documentation path |
| `docs/architecture/contracts/mcp/tools.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests-fix-1/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests-fix-1/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests-fix-1/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests-fix-1/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/evidence/round-1/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/evidence/round-1/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/evidence/round-1/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T0947Z-5f06.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T0951Z-e5c5.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1033Z-b2c9.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1206Z-0411.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1446Z-1435.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1502Z-1fae.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1720Z-17a8.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1843Z-4fc0.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T1945Z-c877.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/.l4/ledger/r-20261203T2017Z-abdf.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-access-requests/verification.md` |  | none | exempt: harness, spec or documentation path |
| `packages/python/mintkey-models/mintkey_models/db.py` | python | relevant | named in the spec |
| `tests/acceptance/openapi_snapshot.json` |  | relevant | named in the spec |
| `tests/architecture/test_rls_coverage.py` |  | relevant | named in the spec |
| `tests/unit/admin_api/test_access_requests_create.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_access_requests_decide.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_access_requests_decide_rules.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_access_requests_isolation.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_access_requests_migration.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_access_requests_operator_routes.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_access_requests_routes.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_audit_schema_access_requests.py` |  | relevant | new test file |

### Changed functions

Diff coverage not measured: coverage.py is not importable in the project environment

### Tests

3244 of 3298 passed, 0 failed, 0 errored, 54 skipped.
61 of 61 new tests passed.
Skipped in files the unit did not touch: `apps.mcp-server.tests.test_bootstrap::test_integration_bootstrap_unauthenticated`, `apps.mcp-server.tests.test_bootstrap::test_integration_discover_without_auth_is_401`, `apps.mcp-server.tests.test_describe_service::test_integration_describe_service_returns_new_fields`, `apps.mcp-server.tests.test_request_token::test_integration_slug_resolves_to_permission_not_found`, `apps.mcp-server.tests.test_request_token::test_integration_unknown_slug_returns_404_error_shape`, `github.com/mintkey/mintkey/packages/go/auditq::TestCompactionTimerTrigger`, `github.com/mintkey/mintkey/services/broker/internal/api/resolve::TestConstantTimeTiming`, `tests.acceptance.test_admin_ui_boot::test_login_page_returns_200`, `tests.acceptance.test_admin_ui_boot::test_login_with_bootstrap_credentials`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/agents/actions/list]`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/services/actions/list]`, `tests.acceptance.test_agent_wire_id_handling::test_get_agent_and_permissions_wire_id_end_to_end`, `tests.acceptance.test_agent_wire_id_handling::test_post_returned_id_round_trips`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_get_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_grant_permission_wire_svc_no_constraints`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_list_api_keys_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_revoke_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_rotate_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_chain::test_create_api_key_with_wire_form_agent_id_a1`, `tests.acceptance.test_api_keys_and_permissions_chain::test_end_to_end_chain`, `tests.acceptance.test_api_keys_and_permissions_chain::test_tenant_permissions_list_returns_grants_a2`, `tests.acceptance.test_async_audit_emission::test_aud_mismatch_rejected_event_emitted_in_strict_mode`, `tests.acceptance.test_async_audit_emission::test_hash_chain_validates_after_async_appends`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_actor_id_non_null`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_event_appears_after_proxy_call`, `tests.acceptance.test_async_audit_emission::test_token_issued_event_appears_after_jwt_issue`, `tests.acceptance.test_budget_config_propagation::test_e2e_config_update_propagation`, `tests.acceptance.test_budget_enforcement::test_e2e_budget_ceiling_5_calls_then_429`, `tests.acceptance.test_budget_manual_reset::test_e2e_manual_reset_allows_next_call`, `tests.acceptance.test_budget_period_rollover::test_e2e_period_rollover_new_counter_created`, `tests.acceptance.test_classical_key::test_classical_key_full_flow`, `tests.acceptance.test_data_plane_resilience::test_expired_jwt_rejected_by_proxy`, `tests.acceptance.test_data_plane_resilience::test_revoked_agent_cannot_issue_jwt`, `tests.acceptance.test_data_plane_resilience::test_vault_down_returns_502_no_cred_leak`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_jwt_rejected`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_strict_mode_rejects_with_403`, `tests.acceptance.test_data_plane_smoke::test_broker_smoke`, `tests.acceptance.test_data_plane_smoke::test_kong_smoke`, `tests.acceptance.test_data_plane_smoke::test_proxy_plugin_smoke`, `tests.acceptance.test_data_plane_smoke::test_vault_adapter_smoke`, `tests.acceptance.test_golden_path::test_ws10_list_versions_end_to_end`, `tests.acceptance.test_golden_path::test_ws8_golden_path_agent_to_upstream`, `tests.acceptance.test_golden_path::test_ws9_vault_grpc_end_to_end`, `tests.acceptance.test_mcp_auth_chain::test_mcp_auth_chain_end_to_end`, `tests.acceptance.test_observability::test_audit_chain_valid`, `tests.acceptance.test_observability::test_prometheus_targets_all_up`, `tests.acceptance.test_ops_hardening::test_cadvisor_returns_metrics`, `tests.acceptance.test_ops_hardening::test_prometheus_alert_rules_loaded`, `tests.acceptance.test_services_uuid_derivation::test_create_api_key_with_svc_wire_form_post_r12`, `tests.acceptance.test_services_uuid_derivation::test_create_service_uuid_derivation_probe`, `tests.acceptance.test_test_service_body_parsing::test_test_service_default_body_no_5xx`, `tests.acceptance.test_test_service_body_parsing::test_test_service_path_with_leading_slash`, `tests.acceptance.test_test_service_body_parsing::test_test_service_unsupported_method_returns_422`, `tests.acceptance.test_test_service_body_parsing::test_test_service_with_health_path_returns_ok`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-fde7e570 | ok | 0.880 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-2a10a363 | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-61c1bf98 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-57bef46c | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-1de391e7 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-9e455bd8 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-98555fc9 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-dc1b1546 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-6b5e907f | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-0e6d573d | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-ad633567 | ok | 0.450 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e864c534 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-7b01b69f | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-0238ad7e | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-008c7d6f | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-00c1d2bc | ok | 0.850 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-589afffe | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-dc862764 | ok | 0.860 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-35009e1e | ok | 0.800 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-57f16681 | ok | 0.800 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-cac43438 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-063c5e76 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-670260c1 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-843d961e | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-103eae67 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-25c3364a | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-1a1c0993 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-4c7bb8be | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e402a87e | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-55d41a4c | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-8601f2a5 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-36a05aee | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-12d05c45 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-34767b7a | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e68e1b8e | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-8177bc0b | ok | 0.960 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-b8bff753 | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Answers to verdict questions

- Q-010 accept C-dc1b1546 by the delegate (claude-fable-5-1 via claude-code): The criterion is satisfied. The list handler checks the status, service_id, requester_agent_id and owner_agent_id filters, then calls set_tenant_context(session, tenant_id) with the path's tenant and only then list_access_requests; the get handler decodes the areq id, calls set_tenant_context(sessio...

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-fde7e570 | agent-access-request-routes › The agent request routes › the route table obeys the family rules | pass | pass | the judge passed it and a discriminating test passes |
| C-2a10a363 | agent-access-request-routes › The agent request routes › any agent asks, lists and cancels | pass | pass | the judge passed it and a discriminating test passes |
| C-61c1bf98 | agent-access-request-routes › The agent request routes › refused bodies and ids | pass | pass | the judge passed it and a discriminating test passes |
| C-57bef46c | agent-access-request-routes › The agent request routes › the service filter and the create reference | pass | pass | the judge passed it and a discriminating test passes |
| C-1de391e7 | agent-access-request-routes › The agent request routes › publishers decide, consumers do not | pass | pass | the judge passed it and a discriminating test passes |
| C-9e455bd8 | agent-access-request-routes › The agent request routes › the decision ttl is checked | pass | pass | the judge passed it and a discriminating test passes |
| C-98555fc9 | agent-access-request-routes › The agent request routes › errors keep their code | pass | pass | the judge passed it and a discriminating test passes |
| C-dc1b1546 | agent-access-request-routes › The operator request routes › list and get | pass | pass | accepted by the delegate (claude-fable-5-1 via claude-code): The criterion is satisfied. The list handler checks the status, service_id, requester_agent_id and owner_agent_id filters, then calls set_tenant_context(session, tenant_id) with the path's tenant and only then list_access_requests; the get... |
| C-6b5e907f | agent-access-request-routes › The operator request routes › approve and deny as an operator | pass | pass | the judge passed it and a discriminating test passes |
| C-0e6d573d | agent-access-request-routes › The operator request routes › no session, extra keys | pass | pass | the judge passed it and a discriminating test passes |
| C-ad633567 | agent-access-request-routes › The operator request routes › the router is registered once | pass | pass | the judge passed it and a discriminating test passes |
| C-e864c534 | agent-access-request-routes › The request tools reach the routes with the caller's key › the lists equal the registry | pass | pass | the judge passed it and a discriminating test passes |
| C-7b01b69f | agent-access-request-routes › The request tools reach the routes with the caller's key › roles | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 2, 3 and 4 of the diff: follow-up call 1 judged its 7 files of those parts together and answered pass (1 not shown: tests/unit/admin_api/test_access_requests_decide.py) |
| C-0238ad7e | agent-access-request-routes › The request tools reach the routes with the caller's key › publisher calls are forwarded | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 2, 3 and 4 of the diff: follow-up call 1 judged its 7 files of those parts together and answered pass (1 not shown: tests/unit/admin_api/test_access_requests_decide.py) |
| C-008c7d6f | agent-access-request-routes › The request tools reach the routes with the caller's key › bad arguments and failures | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 2, 3 and 4 of the diff: follow-up call 1 judged its 7 files of those parts together and answered pass (1 not shown: tests/unit/admin_api/test_access_requests_decide.py) |
| C-00c1d2bc | agent-access-request-routes › The request tools reach the routes with the caller's key › the contract lists the tools | pass | pass | the judge passed it and a discriminating test passes |
| C-589afffe | agent-access-requests › The schema stores access requests › the changelog creates the table | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 3 and 4 of the diff: follow-up call 1 judged its 5 files of those parts together and answered pass |
| C-dc862764 | agent-access-requests › The schema stores access requests › the mirror and the RLS list know the table | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 3 and 4 of the diff: follow-up call 1 judged its 5 files of those parts together and answered pass |
| C-35009e1e | agent-access-requests › The audit contract lists the request events › the contract lists them | pass | pass | the judge passed it and a discriminating test passes |
| C-57f16681 | agent-access-requests › Pending requests end after 72 hours › overdue requests expire once | pass | pass | the judge passed it and a discriminating test passes |
| C-cac43438 | agent-access-requests › Pending requests end after 72 hours › every function sweeps first | pass | pass | the judge passed it and a discriminating test passes |
| C-063c5e76 | agent-access-requests › An agent asks for access to a service › a request is created | pass | pass | the judge passed it and a discriminating test passes |
| C-670260c1 | agent-access-requests › An agent asks for access to a service › a request by service id, and refusals in order | pass | pass | the judge passed it and a discriminating test passes |
| C-843d961e | agent-access-requests › An agent asks for access to a service › the one-pending rule at the database | pass | pass | the judge passed it and a discriminating test passes |
| C-103eae67 | agent-access-requests › An agent asks for access to a service › the view | pass | pass | the judge passed it and a discriminating test passes |
| C-25c3364a | agent-access-requests › A requester cancels its own pending request › cancel, and what cannot be cancelled | pass | pass | the judge passed it and a discriminating test passes |
| C-1a1c0993 | agent-access-requests › A requester cancels its own pending request › a cancel that loses the race | pass | pass | the judge passed it and a discriminating test passes |
| C-4c7bb8be | agent-access-requests › The owner or an operator decides a request › ttl arithmetic and the decision ttl check | pass | pass | the judge passed it and a discriminating test passes |
| C-e402a87e | agent-access-requests › The owner or an operator decides a request › the owner approves | pass | pass | the judge passed it and a discriminating test passes |
| C-55d41a4c | agent-access-requests › The owner or an operator decides a request › an operator approves and the cap applies | pass | pass | the judge passed it and a discriminating test passes |
| C-8601f2a5 | agent-access-requests › The owner or an operator decides a request › a denial | pass | pass | the judge passed it and a discriminating test passes |
| C-36a05aee | agent-access-requests › The owner or an operator decides a request › who may decide, and when | pass | pass | the judge passed it and a discriminating test passes |
| C-12d05c45 | agent-access-requests › The owner or an operator decides a request › approval blocked | pass | pass | the judge passed it and a discriminating test passes |
| C-34767b7a | agent-access-requests › The owner or an operator decides a request › a failing dependency does not leave half a decision | pass | pass | the judge passed it and a discriminating test passes |
| C-e68e1b8e | agent-access-requests › The owner or an operator decides a request › an overdue request cannot be decided | pass | pass | the judge passed it and a discriminating test passes |
| C-8177bc0b | agent-access-requests › Requests are listed by their audience › get | pass | pass | the judge passed it and a discriminating test passes |
| C-b8bff753 | agent-access-requests › Requests are listed by their audience › filters reach the statement | pass | pass | the judge passed it and a discriminating test passes |

## Findings

- [minor, judge] _audit_rule is a pass-through wrapper: The operator routes call decide_access_request through a wrapper whose only purpose is to satisfy the audit-coverage scan.
- [minor, judge] Operator note has no 500-character limit (spec gap) (criterion C-6b5e907f): ApproveRequest and DenyRequest take note as str|None with no length check. The DB check on decision_note would fail with an IntegrityError on a longer note. The spec states the 500-character limit only for the agent decision route.
- [minor, judge] Undeclared file-level noqa in operator routes test: tests/unit/admin_api/test_access_requests_operator_routes.py uses `# ruff: noqa: E402` for the whole file. It is not in the declared suppression list. The same kind of suppression, that fix-1 asked to remove, remains in decide.py (declared).
- [minor, judge] Tenant-context ordering helper is weak (criterion C-dc1b1546): _assert_tenant_before_each_service only checks that a 'statement' event precedes each service event; with the recording session, it cannot tell that the statement was set_tenant_context for the path tenant.
- [minor, judge] Agent routes validate before set_tenant_context (spec gap) (criterion C-2a10a363): The spec says handlers call set_tenant_context first. In agent_access_requests.py the body and query checks run before set_tenant_context. Observable answers are unaffected.
- [minor, judge] the judge called a test inadequate (criterion C-dc1b1546): tests.unit.admin_api.test_access_requests_operator_routes::test_C_dc1b1546_list_and_get

## New tests (red then green, `task.red_ok` in the ledger)

- `apps.mcp-server.tests.test_access_request_tools::test_C_008c7d6f_bad_arguments_answer_422_without_forwarding` (task 5.1): passed
- `apps.mcp-server.tests.test_access_request_tools::test_C_008c7d6f_failures_map_to_the_relayed_status_or_502` (task 5.1): passed
- `apps.mcp-server.tests.test_access_request_tools::test_C_00c1d2bc_contract_lists_the_five_tools` (task 5.1): passed
- `apps.mcp-server.tests.test_access_request_tools::test_C_0238ad7e_publisher_calls_are_forwarded` (task 5.1): passed
- `apps.mcp-server.tests.test_access_request_tools::test_C_7b01b69f_consumer_is_refused_the_publisher_tools` (task 5.1): passed
- `apps.mcp-server.tests.test_access_request_tools::test_C_e864c534_tools_list_equals_the_registry` (task 5.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_063c5e76_a_request_is_created` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_103eae67_view_maps_deciders_and_nulls` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_57f16681_overdue_requests_expire_once` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_670260c1_refusals_in_order_write_nothing` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_670260c1_request_by_service_id_inserts_with_null_reason` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_create::test_C_843d961e_integrity_error_is_request_pending` (task 3.1): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_12d05c45_approval_blocked_leaves_the_request_pending` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_1a1c0993_cancel_that_loses_the_race` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_25c3364a_cancel_updates_audits_and_refuses` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_34767b7a_no_half_decision_and_no_commit` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_36a05aee_who_may_decide_and_when` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_4c7bb8be_ttl_arithmetic_and_decision_ttl_check` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_55d41a4c_operator_approval_uses_the_cap_and_actor` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_8177bc0b_get_returns_the_view_or_not_found` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_8601f2a5_denial_sets_the_row_and_event` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_b8bff753_filters_reach_the_statement` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_cac43438_every_function_sweeps_first` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_e402a87e_owner_approval_writes_the_grant_and_events` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide::test_C_e68e1b8e_overdue_request_cannot_be_decided` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_12d05c45_blocked_approvals_write_nothing` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_1a1c0993_cancel_racing_update_answers_not_pending` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_25c3364a_cancel_flow_refuses_and_writes_once` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_34767b7a_failed_dependency_leaves_no_half_decision` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_36a05aee_decider_authority_and_refusals` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_4c7bb8be_ttl_bounds_and_decision_ttl_types` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_55d41a4c_operator_approval_cap_and_anonymous_decider` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_8177bc0b_get_view_or_not_found` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_8601f2a5_denial_records_note_without_grant` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_b8bff753_list_filters_bind_in_sql` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_cac43438_all_rules_sweep_overdue_first` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_e402a87e_owner_approval_grants_and_audits` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_decide_rules::test_C_e68e1b8e_expired_request_refuses_decision` (task 3.2): passed
- `tests.unit.admin_api.test_access_requests_isolation::test_C_ad633567_operator_request_router_is_registered_once` (task 4.3): passed
- `tests.unit.admin_api.test_access_requests_isolation::test_C_fde7e570_agent_request_route_table_follows_the_family_rules` (task 4.3): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_589afffe_changelog_creates_the_request_table` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_589afffe_changesets_are_named_and_roll_back` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_589afffe_create_table_has_the_documented_shape` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_acceptance_tests_pass_for_the_table` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_and_rls_list_know_the_table` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_model_columns_match_the_create_table` (task 1.1): passed
- `tests.unit.admin_api.test_access_requests_operator_routes::test_C_0e6d573d_no_session_and_extra_keys` (task 4.2): passed
- `tests.unit.admin_api.test_access_requests_operator_routes::test_C_6b5e907f_approve_and_deny` (task 4.2): passed
- `tests.unit.admin_api.test_access_requests_operator_routes::test_C_dc1b1546_list_and_get` (task 4.2): passed
- `tests.unit.admin_api.test_agent_access_requests_routes::test_C_1de391e7_consumers_are_refused_the_incoming_routes` (task 4.1): passed

## Guard events

- guard.test_tamper: tests/architecture/test_rls_coverage.py
- guard.test_tamper: tests/architecture/test_rls_coverage.py
- guard.test_tamper: tests/architecture/test_rls_coverage.py
- guard.test_tamper: tests/architecture/test_rls_coverage.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_access_requests.py
- guard.test_tamper: tests/unit/admin_api/test_access_requests_decide.py
- guard.test_tamper: tests/unit/admin_api/test_access_requests_decide.py
- guard.violation: apps/admin-api/src/admin_api/api/access_requests.py
- guard.test_tamper: tests/acceptance/openapi_snapshot.json
- guard.test_tamper: tests/unit/admin_api/test_access_requests_decide.py
