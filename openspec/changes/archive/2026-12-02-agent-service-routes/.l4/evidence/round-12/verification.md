# Verification: openspec:agent-service-routes: FAIL (round 12)

traceability: 27/27 criteria covered by a discriminating test

- Base: `1b32274d37ef4dc97d4639fb1e8d9793aab734c8`
- Head: `4e9a1c5c780e64187d3c21d05e43a612b03af6e9`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge (claude-sonnet-5-5), 5 call(s), judged in 3 parts and 2 follow-ups, prompt sha256 `aabafe6484d612ecc25a16d3771a9222549fcce0f17c18d0c9f82762f7200cc6`
  - part 1: 16 file(s), 103376 characters, profile claude-judge, reply valid
  - part 2: 7 file(s), 108562 characters, profile claude-judge, reply valid
  - part 3: 31 file(s), 75658 characters, profile claude-judge, reply valid
  - follow-up 1: C-48021709, C-96185b5c, C-3f78eec5, C-601d98f1; files of parts 1, 2 and 3: 13 file(s), 110132 characters, profile claude-judge, reply valid
  - follow-up 2: C-69f40519; files of parts 1 and 3: 6 file(s), 21750 characters, profile claude-judge, reply valid
- Judge replies of claude-judge (this unit, all rounds): valid 28, repaired 0, retried 1, discarded 0; this round: valid
- independence: declared (unverified): claude-judge anthropic (served claude-sonnet-5-5), deepseek deepseek (declared), glm zhipu (declared), deepseek-free deepseek (declared)
- Cost: $5.0550

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 2.7 | base staging@1b32274d37 contained |
| 1 | integrity | ok | 232.8 | 11 sub-checks; scope: 107 changed file(s), 1 held |
| 2 | build | ok | 106.6 |  |
| 3 | tests | ok | 176.1 |  |
| 4 | traceability | ok | 0.3 | 27/27 criteria covered |
| 4a | audit sampling | not_run | 0.0 | roles.verifier_agent is empty |
| 5 | ui test generation | not_run | 0.0 | verifier.playwright.enabled is off |
| 6 | quality | ok | 0.0 | diff coverage not measured: coverage.py is not importable in the project environment |
| 8 | s1 judge | ok | 2.3 | 21/27 criteria judged by jev; the state does not fit 450 tokens even without the excerpt |
| 9 | judge | ok | 120.2 | 5 call(s) |
| 10 | aggregation | ok | 0.0 | FAIL |

## Gates

| Gate | Status | Command | Log |
|---|---|---|---|
| setup | pass | `uv sync --frozen --directory apps/admin-api` | .l4-out/gates/r-20261202T2030Z-d8ac/089-setup.log |
| setup | pass | `uv sync --frozen --directory packages/python/mintkey-models` | .l4-out/gates/r-20261202T2030Z-d8ac/090-setup.log |
| setup | pass | `uv sync --frozen --directory apps/mcp-server` | .l4-out/gates/r-20261202T2030Z-d8ac/091-setup.log |
| setup | pass | `sh .l4/gates/setup-go.sh` | .l4-out/gates/r-20261202T2030Z-d8ac/092-setup.log |
| setup | pass | `pnpm --dir apps/admin-ui install --frozen-lockfile` | .l4-out/gates/r-20261202T2030Z-d8ac/093-setup.log |
| lint | pass | `uv run --frozen --directory apps/admin-api ruff check src/` | .l4-out/gates/r-20261202T2030Z-d8ac/094-lint.log |
| lint | pass | `uv run --frozen --directory packages/python/mintkey-models ruff check mintkey_models/` | .l4-out/gates/r-20261202T2030Z-d8ac/095-lint.log |
| lint | pass | `uv run --frozen --directory apps/mcp-server ruff check src/` | .l4-out/gates/r-20261202T2030Z-d8ac/096-lint.log |
| lint | pass | `sh .l4/gates/lint-go.sh` | .l4-out/gates/r-20261202T2030Z-d8ac/097-lint.log |
| typecheck | pass | `uv run --frozen --directory apps/admin-api mypy --strict src/admin_api/` | .l4-out/gates/r-20261202T2030Z-d8ac/098-typecheck.log |
| typecheck | pass | `uv run --frozen --directory packages/python/mintkey-models mypy --strict mintkey_models/` | .l4-out/gates/r-20261202T2030Z-d8ac/099-typecheck.log |
| typecheck | pass | `pnpm --dir apps/admin-ui exec tsc --noEmit` | .l4-out/gates/r-20261202T2030Z-d8ac/100-typecheck.log |
| test | pass | `sh .l4/gates/test.sh` | .l4-out/gates/r-20261202T2030Z-d8ac/101-test.log |

## Files by part

- part 1: openspec/changes/agent-service-routes-fix-1/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-2/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-3/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-4/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-5/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-6/.openspec.yaml (316 characters)
- part 1: openspec/changes/agent-service-routes-fix-7/.openspec.yaml (334 characters)
- part 1: apps/admin-api/src/admin_api/api/agent.py (908 characters)
- part 1: apps/admin-api/src/admin_api/auth/agent_key_guard.py (2600 characters)
- part 1: tests/unit/admin_api/test_agent_key_guard.py (11823 characters)
- part 1: apps/admin-api/src/admin_api/auth/agent_principal.py (3998 characters)
- part 1: tests/unit/admin_api/test_agent_publishing_service.py (9867 characters)
- part 1: tests/unit/admin_api/test_agent_routes_isolation.py (13492 characters)
- part 1: apps/admin-api/src/admin_api/services/agent_publishing.py (5874 characters)
- part 1: apps/admin-api/src/admin_api/api/agent_services.py (27195 characters)
- part 1: tests/unit/admin_api/test_agent_credential.py (25389 characters)
- part 2: tests/unit/admin_api/test_agent_credential_audit_event.py (12846 characters)
- part 2: tests/unit/admin_api/test_agent_service_error_bodies.py (10795 characters)
- part 2: tests/unit/admin_api/test_agent_service_field_validation.py (10962 characters)
- part 2: tests/unit/admin_api/test_agent_service_update_transaction.py (17809 characters)
- part 2: tests/unit/admin_api/test_agent_services_create.py (20097 characters)
- part 2: tests/unit/admin_api/test_agent_services_update.py (23639 characters)
- part 2: tests/unit/admin_api/test_agent_target_check_bounded.py (12414 characters)
- part 3: tests/unit/admin_api/test_agent_target_check_route_bound.py (12499 characters)
- part 3: tests/unit/admin_api/test_agent_target_check_timeout.py (10555 characters)
- part 3: docs/architecture/contracts/events/audit-event.schema.json (3738 characters)
- part 3: tests/unit/admin_api/test_audit_schema_agent_services.py (5449 characters)
- part 3: apps/admin-api/src/admin_api/db/deps.py (1622 characters)
- part 3: packages/python/mintkey-models/mintkey_models/egress.py (1243 characters)
- part 3: apps/admin-api/src/admin_api/api/internal.py (3259 characters)
- part 3: tests/unit/admin_api/test_agent_key_capacity_burst.py (8184 characters)
- part 3: apps/admin-api/src/admin_api/main.py (2087 characters)
- part 3: tests/acceptance/openapi_snapshot.json (436 characters)
- part 3: openspec/changes/agent-service-routes-fix-1/proposal.md (1980 characters)
- part 3: openspec/changes/agent-service-routes-fix-2/proposal.md (945 characters)
- part 3: openspec/changes/agent-service-routes-fix-3/proposal.md (945 characters)
- part 3: openspec/changes/agent-service-routes-fix-4/proposal.md (944 characters)
- part 3: openspec/changes/agent-service-routes-fix-5/proposal.md (945 characters)
- part 3: openspec/changes/agent-service-routes-fix-6/proposal.md (1774 characters)
- part 3: openspec/changes/agent-service-routes-fix-7/proposal.md (942 characters)
- part 3: openspec/changes/agent-service-routes-fix-1/specs/agent-service-credential/spec.md (3129 characters)
- part 3: openspec/changes/agent-service-routes-fix-2/specs/agent-service-credential/spec.md (1301 characters)
- part 3: openspec/changes/agent-service-routes-fix-3/specs/agent-service-credential/spec.md (1301 characters)
- part 3: openspec/changes/agent-service-routes-fix-4/specs/agent-service-credential/spec.md (1301 characters)
- part 3: openspec/changes/agent-service-routes-fix-5/specs/agent-service-credential/spec.md (1301 characters)
- part 3: openspec/changes/agent-service-routes-fix-6/specs/agent-service-credential/spec.md (2070 characters)
- part 3: openspec/changes/agent-service-routes-fix-1/tasks.md (784 characters)
- part 3: openspec/changes/agent-service-routes-fix-2/tasks.md (417 characters)
- part 3: openspec/changes/agent-service-routes-fix-3/tasks.md (417 characters)
- part 3: openspec/changes/agent-service-routes-fix-4/tasks.md (416 characters)
- part 3: openspec/changes/agent-service-routes-fix-5/tasks.md (417 characters)
- part 3: openspec/changes/agent-service-routes-fix-6/tasks.md (553 characters)
- part 3: openspec/changes/agent-service-routes-fix-7/tasks.md (343 characters)
- part 3: openspec/changes/agent-service-routes/tasks.md (4361 characters)

## Integrity

| Check | Status | Note |
|---|---|---|
| protected paths | ok | no protected path differs from the base |
| pre-existing tests | ok | 15 test file(s) compared with the base; 1 other test file(s) are checked by the run of pre-existing tests |
| red-green freeze | ok | 13 task(s): red and green compared |
| test path freeze | ok | 14 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | ok | 9 new suppression(s), 9 declared |
| tdd history | ok | 16 task(s); red tests passing at head: step 3 |
| python encoding | ok | 24 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | ok | 3009 of 3009 base tests pass on the unit's code with its 15 test and support files at the base (base: evidence) |

Declared suppressions:
- tests/unit/admin_api/test_agent_key_capacity_burst.py:35 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api source; a fix chore may not edit test files, so the c)
- tests/unit/admin_api/test_agent_key_capacity_burst.py:36 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api source; a fix chore may not edit test files, so the c)
- tests/unit/admin_api/test_agent_key_capacity_burst.py:37 # noqa: E402 (declared: Import follows this test module's sys.path setup for the admin-api source; a fix chore may not edit test files, so the c)
- tests/unit/admin_api/test_agent_key_guard.py:35 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_key_guard.py:36 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_key_guard.py:37 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_publishing_service.py:39 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)
- tests/unit/admin_api/test_agent_publishing_service.py:40 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)
- tests/unit/admin_api/test_agent_publishing_service.py:45 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)

## Pre-existing tests changed with an allowance (L4-VER-031)

- tests/acceptance/openapi_snapshot.json kept at head for the run (task 6.1: unfrozen by Q-001)

## Traceability

| Id | Criterion | State | Tests (status, proof) | Not evidence | S1 p |
|---|---|---|---|---|---|
| C-4b7e8c8f | agent-service-credential › A credential is written, never read, and bound to its target › a bearer credential | covered | tests.unit.admin_api.test_agent_credential::test_C_4b7e8c8f_bearer_credential_is_written_and_never_echoed (passed, zero_value) | - | 0.91 |
| C-3be566fb | agent-service-credential › A credential is written, never read, and bound to its target › header and query names | covered | tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_header] (passed, zero_value); tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_query] (passed, zero_value); tests.unit.admi... | - | - |
| C-08831467 | agent-service-credential › A credential is written, never read, and bound to its target › bad values, other owners, a failing vault, an unsupported scheme | covered | tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[array] (passed, zero_value); tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[extra_key] (passed, zero_value); tests.unit.admin_api.test_agent_... | - | - |
| C-6d26cd39 | agent-service-credential › A credential is written, never read, and bound to its target › the row is locked before the vault write | covered | tests.unit.admin_api.test_agent_credential::test_C_6d26cd39_row_is_locked_before_the_vault_write (passed, zero_value) | - | 0.81 |
| C-e79dc506 | agent-service-credential › The new events are in the audit contract › the contract lists them | covered | tests.unit.admin_api.test_audit_schema_agent_services::test_C_e79dc506_credential_cleared_definition (passed, red_assertion); tests.unit.admin_api.test_audit_schema_agent_services::test_C_e79dc506_credential_events_mapped_and_in_one_of (passed, red_assertion); tests.unit.admin_api.test_audit_schema_... | - | 0.92 |
| C-48021709 | agent-service-routes › The agent routes are separate from the operator routes › the route table | covered | tests.unit.admin_api.test_agent_routes_isolation::test_C_48021709_agent_route_table_and_snapshot (passed, red_assertion) | - | 0.89 |
| C-96185b5c | agent-service-routes › The agent routes are separate from the operator routes › a cookie-less POST reaches authentication | covered | tests.unit.admin_api.test_agent_routes_isolation::test_C_96185b5c_cookieless_post_reaches_agent_authentication (passed, red_assertion) | - | 0.95 |
| C-25c5b05b | agent-service-routes › The agent routes are separate from the operator routes › a consumer key is refused | covered | tests.unit.admin_api.test_agent_routes_isolation::test_C_25c5b05b_consumer_is_refused_on_each_route (passed, red_assertion) | - | 0.94 |
| C-00b5d763 | agent-service-routes › Every error of the service routes has one body › one body shape | covered | tests.unit.admin_api.test_agent_service_error_bodies::test_C_00b5d763_every_refusal_has_one_exact_body (passed, zero_value) | - | 0.95 |
| C-b64100a4 | agent-service-routes › The owned service lookup is one function › references | covered | tests.unit.admin_api.test_agent_publishing_service::test_C_b64100a4_parse_service_ref_decodes_ids_and_passes_slugs (passed, zero_value) | - | 0.93 |
| C-404b5f68 | agent-service-routes › The owned service lookup is one function › ownership | covered | tests.unit.admin_api.test_agent_publishing_service::test_C_404b5f68_require_owned_service_returns_owned_and_refuses_others (passed, zero_value) | - | 0.94 |
| C-7d79dfe4 | agent-service-routes › The owned service lookup is one function › the view | covered | tests.unit.admin_api.test_agent_publishing_service::test_C_7d79dfe4_service_view_has_twelve_keys_and_nullable_timestamps (passed, zero_value) | - | 0.90 |
| C-a7c250ac | agent-service-routes › A publisher creates a service › a service is created | covered | tests.unit.admin_api.test_agent_services_create::test_C_a7c250ac_create_returns_returning_row_and_writes_event (passed, zero_value); tests.unit.admin_api.test_agent_services_create::test_C_a7c250ac_create_uses_the_name_as_display_name (passed, zero_value) | - | 0.84 |
| C-b190eac4 | agent-service-routes › A publisher creates a service › refused bodies | covered | tests.unit.admin_api.test_agent_services_create::test_C_b190eac4_refused_body_has_one_error_body_and_no_insert[bad_name] (passed, zero_value); tests.unit.admin_api.test_agent_services_create::test_C_b190eac4_refused_body_has_one_error_body_and_no_insert[extra_owner] (passed, zero_value); tests.unit.... | - | - |
| C-c7dc1fce | agent-service-routes › A publisher creates a service › a taken slug | covered | tests.unit.admin_api.test_agent_services_create::test_C_c7dc1fce_existing_slug_conflicts_without_an_insert (passed, zero_value); tests.unit.admin_api.test_agent_services_create::test_C_c7dc1fce_integrity_error_conflicts (passed, zero_value) | - | 0.94 |
| C-c4f8c198 | agent-service-routes › A publisher lists its own services › the list is the caller's | covered | tests.unit.admin_api.test_agent_services_create::test_C_c4f8c198_list_returns_the_callers_services (passed, zero_value); tests.unit.admin_api.test_agent_services_create::test_C_c4f8c198_list_without_owned_services_is_empty (passed, zero_value) | - | 0.92 |
| C-d225b1e7 | agent-service-routes › A publisher updates only its own services › a metadata edit keeps the credential, a changed target clears it | covered | tests.unit.admin_api.test_agent_services_update::test_C_d225b1e7_auth_scheme_change_clears_the_credential (passed, zero_value); tests.unit.admin_api.test_agent_services_update::test_C_d225b1e7_base_url_change_clears_the_credential (passed, zero_value); tests.unit.admin_api.test_agent_services_update... | - | 0.94 |
| C-ce4c7660 | agent-service-routes › A publisher updates only its own services › a changed target without a credential, nothing changed, refused | covered | tests.unit.admin_api.test_agent_services_update::test_C_ce4c7660_changed_target_without_credential_deletes_without_event (passed, zero_value); tests.unit.admin_api.test_agent_services_update::test_C_ce4c7660_refused_target_writes_nothing (passed, zero_value); tests.unit.admin_api.test_agent_services... | - | 0.94 |
| C-f996158c | agent-service-routes › A publisher updates only its own services › not the owner | covered | tests.unit.admin_api.test_agent_services_update::test_C_f996158c_not_owned_patch_is_refused_without_update[no_owner] (passed, zero_value); tests.unit.admin_api.test_agent_services_update::test_C_f996158c_not_owned_patch_is_refused_without_update[other_agent] (passed, zero_value); tests.unit.admin_ap... | - | 0.95 |
| C-9092a793 | agent-service-routes › A publisher updates only its own services › refused bodies | covered | tests.unit.admin_api.test_agent_services_update::test_C_9092a793_refused_body_answers_422_and_runs_no_service_statement[empty] (passed, zero_value); tests.unit.admin_api.test_agent_services_update::test_C_9092a793_refused_body_answers_422_and_runs_no_service_statement[name_key] (passed, zero_value);... | - | 0.92 |
| C-ec735b1d | agent-service-routes › A publisher updates only its own services › the row is locked first | covered | tests.unit.admin_api.test_agent_services_update::test_C_ec735b1d_row_is_locked_before_every_update_and_delete (passed, zero_value) | - | 0.84 |
| C-c2386573 | agent-service-credential › Unknown agent keys on the agent routes cannot slow the MCP server's key checks — feedback FB-001 › Unknown agent keys on the agent routes cannot slow the MCP server's key checks | covered | tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_agent_keys_do_not_wait_on_internal_capacity (passed, zero_value); tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_full_agent_capacity_answers_503_at_once (passed, zero_value); tests.unit.admin_api.test_agent_key_guard::test_C_c238... | - | - |
| C-3f78eec5 | agent-service-credential › The target check of an agent-supplied URL is bounded in time and holds no database connection — feedback FB-002 › The target check of an agent-supplied URL is bounded in time and holds no database connection | covered | tests.unit.admin_api.test_agent_target_check_bounded::test_C_3f78eec5_create_slow_target_is_bounded_without_a_connection[base_url] (passed, red_assertion); tests.unit.admin_api.test_agent_target_check_bounded::test_C_3f78eec5_create_slow_target_is_bounded_without_a_connection[openapi_url] (passed, r... | - | - |
| C-50c7880c | agent-service-credential › service.credential.set matches its schema — feedback FB-003 › service.credential.set matches its schema | covered | tests.unit.admin_api.test_agent_credential_audit_event::test_C_50c7880c_credential_set_event_targets_the_service_and_validates (passed, red_assertion) | - | 0.93 |
| C-2a3254e4 | agent-service-credential › Invalid field values answer 422, never 500 or a silent 200 — feedback FB-004 › Invalid field values answer 422, never 500 or a silent 200 | covered | tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[257_chars] (passed, red_assertion); tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[empty] (passed, red_as... | - | - |
| C-601d98f1 | agent-service-credential › A PATCH that changes a service's target answers 200 and stores the change — feedback FB-005 › A PATCH that changes a service's target answers 200 and stores the change | covered | tests.unit.admin_api.test_agent_service_update_transaction::test_C_601d98f1_changed_base_url_commits_update_clear_and_audit (passed, red_assertion); tests.unit.admin_api.test_agent_service_update_transaction::test_C_601d98f1_changed_openapi_url_commits_the_update_and_audit (passed, red_assertion) | - | 0.91 |
| C-69f40519 | agent-service-credential › Requests beyond the agent routes' key-check capacity are refused at once — feedback FB-006 › Requests beyond the agent routes' key-check capacity are refused at once | covered | tests.unit.admin_api.test_agent_key_capacity_burst::test_C_69f40519_burst_beyond_capacity_refuses_excess_at_once (passed, red_assertion) | - | 0.87 |

## Evidence

### Needs attention

- out of scope: `packages/python/mintkey-models/mintkey_models/egress.py` (module `python`)
- diff coverage not measured: coverage.py is not importable in the project environment

### Files

| Path | Module | Label | Why |
|---|---|---|---|
| `.serena/memories/harness/lessons.md` |  | none | exempt: harness, spec or documentation path |
| `apps/admin-api/src/admin_api/api/agent.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/agent_services.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/api/internal.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/auth/agent_key_guard.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/auth/agent_principal.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/db/deps.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/main.py` | admin-api | relevant | named in the spec |
| `apps/admin-api/src/admin_api/services/agent_publishing.py` | admin-api | relevant | named in the spec |
| `docs/architecture/contracts/events/audit-event.schema.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-1/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-2/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-2/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-2/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-2/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-2/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-3/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-3/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-3/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-3/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-3/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-4/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-4/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-4/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-4/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-4/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-5/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-5/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-5/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-5/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-5/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/specs/agent-service-credential/spec.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-6/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-7/.l4/fix.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-7/.openspec.yaml` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-7/proposal.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes-fix-7/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-10/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-10/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-11/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-11/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-11/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-2/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-2/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-3/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-3/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-3/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-4/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-4/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-4/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-5/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-5/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-5/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-6/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-6/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-6/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-7/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-7/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-7/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-8/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-8/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-8/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-9/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-9/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261127T1729Z-559f.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261127T2004Z-3d36.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261127T2226Z-441e.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261127T2304Z-99a7.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261128T0035Z-135b.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261202T1857Z-6d62.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261202T1927Z-2543.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261202T1936Z-05e6.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261202T1939Z-74d1.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/ledger/r-20261202T2030Z-d8ac.jsonl` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/feedback.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/questions.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/tasks.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/verification.md` |  | none | exempt: harness, spec or documentation path |
| `packages/python/mintkey-models/mintkey_models/egress.py` | python | out_of_scope | module `python` is not named in the spec |
| `tests/acceptance/openapi_snapshot.json` |  | relevant | named in the spec |
| `tests/unit/admin_api/test_agent_credential.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_credential_audit_event.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_key_capacity_burst.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_key_guard.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_publishing_service.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_routes_isolation.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_service_error_bodies.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_service_field_validation.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_service_update_transaction.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_services_create.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_services_update.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_target_check_bounded.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_target_check_route_bound.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_agent_target_check_timeout.py` |  | relevant | new test file |
| `tests/unit/admin_api/test_audit_schema_agent_services.py` |  | relevant | new test file |

### Changed functions

Diff coverage not measured: coverage.py is not importable in the project environment

### Tests

3111 of 3165 passed, 0 failed, 0 errored, 54 skipped.
101 of 101 new tests passed.
Skipped in files the unit did not touch: `apps.mcp-server.tests.test_bootstrap::test_integration_bootstrap_unauthenticated`, `apps.mcp-server.tests.test_bootstrap::test_integration_discover_without_auth_is_401`, `apps.mcp-server.tests.test_describe_service::test_integration_describe_service_returns_new_fields`, `apps.mcp-server.tests.test_request_token::test_integration_slug_resolves_to_permission_not_found`, `apps.mcp-server.tests.test_request_token::test_integration_unknown_slug_returns_404_error_shape`, `github.com/mintkey/mintkey/packages/go/auditq::TestCompactionTimerTrigger`, `github.com/mintkey/mintkey/services/broker/internal/api/resolve::TestConstantTimeTiming`, `tests.acceptance.test_admin_ui_boot::test_login_page_returns_200`, `tests.acceptance.test_admin_ui_boot::test_login_with_bootstrap_credentials`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/agents/actions/list]`, `tests.acceptance.test_admin_ui_boot::test_resource_list_returns_200_with_data[/admin/api/resources/services/actions/list]`, `tests.acceptance.test_agent_wire_id_handling::test_get_agent_and_permissions_wire_id_end_to_end`, `tests.acceptance.test_agent_wire_id_handling::test_post_returned_id_round_trips`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_get_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_grant_permission_wire_svc_no_constraints`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_list_api_keys_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_revoke_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_carry_forward::test_rotate_api_key_wire_agent_id`, `tests.acceptance.test_api_keys_and_permissions_chain::test_create_api_key_with_wire_form_agent_id_a1`, `tests.acceptance.test_api_keys_and_permissions_chain::test_end_to_end_chain`, `tests.acceptance.test_api_keys_and_permissions_chain::test_tenant_permissions_list_returns_grants_a2`, `tests.acceptance.test_async_audit_emission::test_aud_mismatch_rejected_event_emitted_in_strict_mode`, `tests.acceptance.test_async_audit_emission::test_hash_chain_validates_after_async_appends`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_actor_id_non_null`, `tests.acceptance.test_async_audit_emission::test_proxy_hit_event_appears_after_proxy_call`, `tests.acceptance.test_async_audit_emission::test_token_issued_event_appears_after_jwt_issue`, `tests.acceptance.test_budget_config_propagation::test_e2e_config_update_propagation`, `tests.acceptance.test_budget_enforcement::test_e2e_budget_ceiling_5_calls_then_429`, `tests.acceptance.test_budget_manual_reset::test_e2e_manual_reset_allows_next_call`, `tests.acceptance.test_budget_period_rollover::test_e2e_period_rollover_new_counter_created`, `tests.acceptance.test_classical_key::test_classical_key_full_flow`, `tests.acceptance.test_data_plane_resilience::test_expired_jwt_rejected_by_proxy`, `tests.acceptance.test_data_plane_resilience::test_revoked_agent_cannot_issue_jwt`, `tests.acceptance.test_data_plane_resilience::test_vault_down_returns_502_no_cred_leak`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_jwt_rejected`, `tests.acceptance.test_data_plane_resilience::test_wrong_scope_strict_mode_rejects_with_403`, `tests.acceptance.test_data_plane_smoke::test_broker_smoke`, `tests.acceptance.test_data_plane_smoke::test_kong_smoke`, `tests.acceptance.test_data_plane_smoke::test_proxy_plugin_smoke`, `tests.acceptance.test_data_plane_smoke::test_vault_adapter_smoke`, `tests.acceptance.test_golden_path::test_ws10_list_versions_end_to_end`, `tests.acceptance.test_golden_path::test_ws8_golden_path_agent_to_upstream`, `tests.acceptance.test_golden_path::test_ws9_vault_grpc_end_to_end`, `tests.acceptance.test_mcp_auth_chain::test_mcp_auth_chain_end_to_end`, `tests.acceptance.test_observability::test_audit_chain_valid`, `tests.acceptance.test_observability::test_prometheus_targets_all_up`, `tests.acceptance.test_ops_hardening::test_cadvisor_returns_metrics`, `tests.acceptance.test_ops_hardening::test_prometheus_alert_rules_loaded`, `tests.acceptance.test_services_uuid_derivation::test_create_api_key_with_svc_wire_form_post_r12`, `tests.acceptance.test_services_uuid_derivation::test_create_service_uuid_derivation_probe`, `tests.acceptance.test_test_service_body_parsing::test_test_service_default_body_no_5xx`, `tests.acceptance.test_test_service_body_parsing::test_test_service_path_with_leading_slash`, `tests.acceptance.test_test_service_body_parsing::test_test_service_unsupported_method_returns_422`, `tests.acceptance.test_test_service_body_parsing::test_test_service_with_health_path_returns_ok`

## S1 (recorded for calibration, never decides)

| Criterion | Status | p | Model | Engine | Note |
|---|---|---|---|---|---|
| C-4b7e8c8f | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-3be566fb | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-08831467 | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-6d26cd39 | ok | 0.810 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-e79dc506 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-48021709 | ok | 0.890 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-96185b5c | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-25c5b05b | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-00b5d763 | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-b64100a4 | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-404b5f68 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-7d79dfe4 | ok | 0.900 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-a7c250ac | ok | 0.840 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-b190eac4 | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-c7dc1fce | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-c4f8c198 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-d225b1e7 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-ce4c7660 | ok | 0.940 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-f996158c | ok | 0.950 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-9092a793 | ok | 0.920 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-ec735b1d | ok | 0.840 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-c2386573 | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-3f78eec5 | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-50c7880c | ok | 0.930 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-2a3254e4 | unavailable | - | - | jev | the state does not fit 450 tokens even without the excerpt |
| C-601d98f1 | ok | 0.910 | jev-1.13.0 | jev | evidence cut to fit the budget |
| C-69f40519 | ok | 0.870 | jev-1.13.0 | jev | evidence cut to fit the budget |

## Answers to verdict questions

- Q-002 accept C-4b7e8c8f by human: The tracing test test_C_4b7e8c8f_bearer_credential_is_written_and_never_echoed passes with a zero-value proof and asserts the scenario: one put_credential call with the value as plaintext, the base URL as target_url and egress_scope public, no statement naming egress_scope, exactly the three answer ...
- Q-003 accept C-3be566fb by human: The parametrised tracing tests test_C_3be566fb_header_and_query_names_follow_the_scheme pass with zero-value proofs and cover each case of the scenario: a missing or reserved header name, a header name on a bearer service and a missing query parameter answer 422, and X-Api-Key reaches put_credential...
- Q-004 accept C-08831467 by human: The tracing tests test_C_08831467_* pass with zero-value proofs and cover the bad values, the other owner's service, the failing vault and the unsupported scheme with the bodies of the requirement, and they assert no metadata statement, no event and no put_credential call where the scenario says so....
- Q-005 accept C-6d26cd39 by human: The tracing test test_C_6d26cd39_row_is_locked_before_the_vault_write passes with a zero-value proof and asserts the order of the scenario: the tenant context first, then the services statement with FOR UPDATE, then put_credential, and every metadata statement and audit call after it. Answered by th...
- Q-006 accept C-50c7880c by human: The tracing test test_C_50c7880c_credential_set_event_targets_the_service_and_validates failed at red and passes now: the emitted service.credential.set event has target_type service and the service's id, and it validates against its definition in audit-event.schema.json. Answered by the repository ...
- Q-007 accept H-0567faca by human: The change to mintkey_models/egress.py is the one feedback FB-002 asked for: the target check waits for the resolver for at most RESOLVE_TIMEOUT_SECONDS and refuses a name still unresolved as unresolvable; nothing else in that module changed. Answered by the repository owner's delegate.

## Criteria

| Id | Criterion | Judge | Result | Reason |
|---|---|---|---|---|
| C-4b7e8c8f | agent-service-credential › A credential is written, never read, and bound to its target › a bearer credential | pass | pass | accepted by human: The tracing test test_C_4b7e8c8f_bearer_credential_is_written_and_never_echoed passes with a zero-value proof and asserts the scenario: one put_credential call with the value as plaintext, the base URL as target_url and egress_scope public, no statement naming egress_scope, exactl... |
| C-3be566fb | agent-service-credential › A credential is written, never read, and bound to its target › header and query names | pass | pass | accepted by human: The parametrised tracing tests test_C_3be566fb_header_and_query_names_follow_the_scheme pass with zero-value proofs and cover each case of the scenario: a missing or reserved header name, a header name on a bearer service and a missing query parameter answer 422, and X-Api-Key rea... |
| C-08831467 | agent-service-credential › A credential is written, never read, and bound to its target › bad values, other owners, a failing vault, an unsupported scheme | pass | pass | accepted by human: The tracing tests test_C_08831467_* pass with zero-value proofs and cover the bad values, the other owner's service, the failing vault and the unsupported scheme with the bodies of the requirement, and they assert no metadata statement, no event and no put_credential call where th... |
| C-6d26cd39 | agent-service-credential › A credential is written, never read, and bound to its target › the row is locked before the vault write | pass | pass | accepted by human: The tracing test test_C_6d26cd39_row_is_locked_before_the_vault_write passes with a zero-value proof and asserts the order of the scenario: the tenant context first, then the services statement with FOR UPDATE, then put_credential, and every metadata statement and audit call after... |
| C-e79dc506 | agent-service-credential › The new events are in the audit contract › the contract lists them | pass | pass | the judge passed it and a discriminating test passes |
| C-48021709 | agent-service-routes › The agent routes are separate from the operator routes › the route table | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1 and 3 of the diff: follow-up call 1 judged its 7 files of those parts together and answered pass |
| C-96185b5c | agent-service-routes › The agent routes are separate from the operator routes › a cookie-less POST reaches authentication | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1 and 3 of the diff: follow-up call 1 judged its 6 files of those parts together and answered pass |
| C-25c5b05b | agent-service-routes › The agent routes are separate from the operator routes › a consumer key is refused | pass | pass | the judge passed it and a discriminating test passes |
| C-00b5d763 | agent-service-routes › Every error of the service routes has one body › one body shape | pass | pass | the judge passed it and a discriminating test passes |
| C-b64100a4 | agent-service-routes › The owned service lookup is one function › references | pass | pass | the judge passed it and a discriminating test passes |
| C-404b5f68 | agent-service-routes › The owned service lookup is one function › ownership | pass | pass | the judge passed it and a discriminating test passes |
| C-7d79dfe4 | agent-service-routes › The owned service lookup is one function › the view | pass | pass | the judge passed it and a discriminating test passes |
| C-a7c250ac | agent-service-routes › A publisher creates a service › a service is created | pass | pass | the judge passed it and a discriminating test passes |
| C-b190eac4 | agent-service-routes › A publisher creates a service › refused bodies | pass | pass | the judge passed it and a discriminating test passes |
| C-c7dc1fce | agent-service-routes › A publisher creates a service › a taken slug | pass | pass | the judge passed it and a discriminating test passes |
| C-c4f8c198 | agent-service-routes › A publisher lists its own services › the list is the caller's | pass | pass | the judge passed it and a discriminating test passes |
| C-d225b1e7 | agent-service-routes › A publisher updates only its own services › a metadata edit keeps the credential, a changed target clears it | pass | pass | the judge passed it and a discriminating test passes |
| C-ce4c7660 | agent-service-routes › A publisher updates only its own services › a changed target without a credential, nothing changed, refused | pass | pass | the judge passed it and a discriminating test passes |
| C-f996158c | agent-service-routes › A publisher updates only its own services › not the owner | pass | pass | the judge passed it and a discriminating test passes |
| C-9092a793 | agent-service-routes › A publisher updates only its own services › refused bodies | pass | pass | the judge passed it and a discriminating test passes |
| C-ec735b1d | agent-service-routes › A publisher updates only its own services › the row is locked first | pass | pass | the judge passed it and a discriminating test passes |
| C-c2386573 | agent-service-credential › Unknown agent keys on the agent routes cannot slow the MCP server's key checks — feedback FB-001 › Unknown agent keys on the agent routes cannot slow the MCP server's key checks | pass | pass | the judge passed it and a discriminating test passes |
| C-3f78eec5 | agent-service-credential › The target check of an agent-supplied URL is bounded in time and holds no database connection — feedback FB-002 › The target check of an agent-supplied URL is bounded in time and holds no database connection | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 2 and 3 of the diff: follow-up call 1 judged its 6 files of those parts together and answered pass |
| C-50c7880c | agent-service-credential › service.credential.set matches its schema — feedback FB-003 › service.credential.set matches its schema | pass | pass | accepted by human: The tracing test test_C_50c7880c_credential_set_event_targets_the_service_and_validates failed at red and passes now: the emitted service.credential.set event has target_type service and the service's id, and it validates against its definition in audit-event.schema.json. Answered... |
| C-2a3254e4 | agent-service-credential › Invalid field values answer 422, never 500 or a silent 200 — feedback FB-004 › Invalid field values answer 422, never 500 or a silent 200 | pass | pass | the judge passed it and a discriminating test passes |
| C-601d98f1 | agent-service-credential › A PATCH that changes a service's target answers 200 and stores the change — feedback FB-005 › A PATCH that changes a service's target answers 200 and stores the change | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1, 2 and 3 of the diff: follow-up call 1 judged its 5 files of those parts together and answered pass |
| C-69f40519 | agent-service-credential › Requests beyond the agent routes' key-check capacity are refused at once — feedback FB-006 › Requests beyond the agent routes' key-check capacity are refused at once | pass | pass | the judge passed it and a discriminating test passes; its evidence was split over parts 1 and 3 of the diff: follow-up call 2 judged its 6 files of those parts together and answered pass |

## Findings

- [minor, judge] Route-table test asserts main.py wiring by source text (criterion C-48021709): The test checks the main.py import and include by AST, acceptable but brittle.
- [minor, judge] Admitted unknown key code is mintkey:invalid_agent_key, not mintkey:auth_required (spec gap) (criterion C-69f40519): The criterion text says admitted requests answer 401 mintkey:auth_required. Answer Q-001 settles this as mintkey:invalid_agent_key, and the code and test follow that answer.
- [major, feedback] FB-005 not addressed: Not confirmable in this part: agent_services.py replaces session.commit() with session.rollback() ...: Judged not addressed: Not confirmable in this part: agent_services.py replaces session.commit() with session.rollback() before the target check, but the real-AsyncSession test and deps.py are in other parts. Read and reproduced with the same session pattern: the update path calls session.commit() inside the request session's begin() block (agent_services.py ~467) and then runs set_tenant_context (~473); SQLAlchemy 2.1 refuses a statement after that commit (InvalidRequestError: Can't operate on closed transaction inside context manager), so the route answers 500. The unit tests use a fake sessi...
- [major, feedback] FB-006 not addressed: Not confirmable in this part: agent_principal.py takes the slot via capacity.acquire() before open...: Judged not addressed: Not confirmable in this part: agent_principal.py takes the slot via capacity.acquire() before opening a session, but internal.py and the burst test are in part 3. Ran with stubbed sessions: 20 concurrent unknown well-formed keys, 4 slots, 0.3 s per verify gave 0 answers 503 and 20 answers 401 in 1.57 s, so 16 waited for a slot. The capacity check (agent_principal.py ~161-165) happens before a database session is opened and two statements run, and the slot is taken later (internal.py ~94-97), so a burst passes the check and then waits.

## Fix unit

Escalated: feedback round limit reached (6)

## Feedback

- FB-005: not addressed: Not confirmable in this part: agent_services.py replaces session.commit() with session.rollback() before the target check, but the real-AsyncSession test and deps.py are in other parts.
- FB-006: not addressed: Not confirmable in this part: agent_principal.py takes the slot via capacity.acquire() before opening a session, but internal.py and the burst test are in part 3.

## New tests (red then green, `task.red_ok` in the ledger)

- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[array]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[extra_key]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[unreadable_json]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[carriage_return]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[empty]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[line_feed]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[nul]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[too_long]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_failing_vault_answers_502_before_metadata` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_other_owner_answers_403_without_a_write` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_unsupported_scheme_answers_422_without_a_vault_call` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_header]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_query]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_bad_characters]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_connection]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_content_length]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_host]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_missing]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_transfer_encoding]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_valid]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_x_mintkey]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_x_mintkey_lower]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[query_missing]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[query_valid]` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_4b7e8c8f_bearer_credential_is_written_and_never_echoed` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential::test_C_6d26cd39_row_is_locked_before_the_vault_write` (task 4.1): passed
- `tests.unit.admin_api.test_agent_credential_audit_event::test_C_50c7880c_credential_set_event_targets_the_service_and_validates` (task 1.3): passed
- `tests.unit.admin_api.test_agent_key_capacity_burst::test_C_69f40519_burst_beyond_capacity_refuses_excess_at_once` (task 1.2): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_agent_keys_do_not_wait_on_internal_capacity` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_full_agent_capacity_answers_503_at_once` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[bad_alphabet]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[empty]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[long]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[lowercase]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[no_prefix]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[short]` (task 1.1): passed
- `tests.unit.admin_api.test_agent_publishing_service::test_C_404b5f68_require_owned_service_returns_owned_and_refuses_others` (task 1.1): passed
- `tests.unit.admin_api.test_agent_publishing_service::test_C_7d79dfe4_service_view_has_twelve_keys_and_nullable_timestamps` (task 1.1): passed
- `tests.unit.admin_api.test_agent_publishing_service::test_C_b64100a4_parse_service_ref_decodes_ids_and_passes_slugs` (task 1.1): passed
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_25c5b05b_consumer_is_refused_on_each_route` (task 6.1): passed
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_48021709_agent_route_table_and_snapshot` (task 6.1): passed
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_96185b5c_cookieless_post_reaches_agent_authentication` (task 6.1): passed
- `tests.unit.admin_api.test_agent_service_error_bodies::test_C_00b5d763_every_refusal_has_one_exact_body` (task 3.1): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[257_chars]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[empty]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[auth_scheme]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[base_url]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[description]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[display_name]` (task 1.4): passed
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[openapi_url]` (task 1.4): passed

## Guard events

- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.test_tamper: tests/acceptance/openapi_snapshot.json
- guard.test_tamper: tests/unit/admin_api/test_agent_key_capacity_burst.py
