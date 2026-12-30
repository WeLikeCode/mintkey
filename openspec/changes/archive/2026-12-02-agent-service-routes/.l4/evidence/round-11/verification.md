# Verification: openspec:agent-service-routes: FAIL (round 11)

traceability: not checked (an earlier step failed)

- Base: `1b32274d37ef4dc97d4639fb1e8d9793aab734c8`
- Head: `a6517b471e81e6e63fe2c3d29d1c6aaa9993b6ca`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge, 0 call(s), prompt sha256 `-`

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | ok | 2.4 | base staging@1b32274d37 contained |
| 1 | integrity | failed | 1.6 | an inline suppression was not declared; scope: 100 changed file(s), 1 held |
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
| pre-existing tests | ok | 15 test file(s) compared with the base; 1 other test file(s) are checked by the run of pre-existing tests |
| red-green freeze | ok | 13 task(s): red and green compared |
| test path freeze | ok | 13 harness step commit(s) checked |
| content scan | ok | no result-manipulating construct in the changed support and runner files |
| gate configuration | skipped | no gate or runner configuration file changed |
| test awareness | ok | no production line reacts to the test run |
| suppressions | failed | 9 new suppression(s), 6 declared |
| tdd history | ok | 16 task(s); red tests passing at head: step 3 |
| python encoding | ok | 24 Python file(s) added or changed, each read, none declares another encoding |
| pre-existing tests still pass | skipped | step 1 already failed |

Declared suppressions:
- tests/unit/admin_api/test_agent_key_guard.py:35 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_key_guard.py:36 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_key_guard.py:37 # noqa: E402 (declared: admin_api is imported after the sys.path setup this test file shares with the other admin-api unit tests.)
- tests/unit/admin_api/test_agent_publishing_service.py:39 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)
- tests/unit/admin_api/test_agent_publishing_service.py:40 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)
- tests/unit/admin_api/test_agent_publishing_service.py:45 # noqa: E402 (declared: Import follows sys.path setup for the admin-api and mintkey-models sources, as the existing unit tests do.)

## Evidence

### Needs attention

- out of scope: `packages/python/mintkey-models/mintkey_models/egress.py` (module `python`)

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
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/evidence.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-1/verification.md` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-10/verdict.json` |  | none | exempt: harness, spec or documentation path |
| `openspec/changes/agent-service-routes/.l4/evidence/round-10/verification.md` |  | none | exempt: harness, spec or documentation path |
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

Diff coverage not run.

### Tests

Tests-ran check not run.

## Criteria

None judged.

## Findings

- [major, deterministic] an inline suppression was not declared: tests/unit/admin_api/test_agent_key_capacity_burst.py:35 # noqa: E402, tests/unit/admin_api/test_agent_key_capacity_burst.py:36 # noqa: E402, tests/unit/admin_api/test_agent_key_capacity_burst.py:37 # noqa: E402. Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Fix unit

Fix unit 7 is created for these tasks:
- F-6eb0cc43 an inline suppression was not declared

## Needs a human

- scope: `packages/python/mintkey-models/mintkey_models/egress.py` changes module `python`, which the spec does not name

## New tests (red then green, `task.red_ok` in the ledger)

- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[array]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[extra_key]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_body_shape_answers_422_without_a_write[unreadable_json]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[carriage_return]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[empty]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[line_feed]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[nul]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_bad_value_answers_422_without_a_write[too_long]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_failing_vault_answers_502_before_metadata` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_other_owner_answers_403_without_a_write` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_08831467_unsupported_scheme_answers_422_without_a_vault_call` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_header]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[bearer_with_query]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_bad_characters]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_connection]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_content_length]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_host]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_missing]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_transfer_encoding]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_valid]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_x_mintkey]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[header_x_mintkey_lower]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[query_missing]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_3be566fb_header_and_query_names_follow_the_scheme[query_valid]` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_4b7e8c8f_bearer_credential_is_written_and_never_echoed` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential::test_C_6d26cd39_row_is_locked_before_the_vault_write` (task 4.1): not in the report
- `tests.unit.admin_api.test_agent_credential_audit_event::test_C_50c7880c_credential_set_event_targets_the_service_and_validates` (task 1.3): not in the report
- `tests.unit.admin_api.test_agent_key_capacity_burst::test_C_69f40519_burst_beyond_capacity_refuses_excess_at_once` (task 1.2): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_agent_keys_do_not_wait_on_internal_capacity` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_full_agent_capacity_answers_503_at_once` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[bad_alphabet]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[empty]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[long]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[lowercase]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[no_prefix]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_key_guard::test_C_c2386573_wrong_shape_is_401_without_a_verify[short]` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_publishing_service::test_C_404b5f68_require_owned_service_returns_owned_and_refuses_others` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_publishing_service::test_C_7d79dfe4_service_view_has_twelve_keys_and_nullable_timestamps` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_publishing_service::test_C_b64100a4_parse_service_ref_decodes_ids_and_passes_slugs` (task 1.1): not in the report
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_25c5b05b_consumer_is_refused_on_each_route` (task 6.1): not in the report
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_48021709_agent_route_table_and_snapshot` (task 6.1): not in the report
- `tests.unit.admin_api.test_agent_routes_isolation::test_C_96185b5c_cookieless_post_reaches_agent_authentication` (task 6.1): not in the report
- `tests.unit.admin_api.test_agent_service_error_bodies::test_C_00b5d763_every_refusal_has_one_exact_body` (task 3.1): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[257_chars]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_create_refuses_bad_display_name_without_insert[empty]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[auth_scheme]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[base_url]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[description]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[display_name]` (task 1.4): not in the report
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_a_null_field_without_update[openapi_url]` (task 1.4): not in the report

## Guard events

- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.test_tamper: tests/acceptance/openapi_snapshot.json
