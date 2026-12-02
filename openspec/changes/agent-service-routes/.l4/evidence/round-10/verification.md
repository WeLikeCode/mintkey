# Verification: openspec:agent-service-routes: FAIL (round 10)

traceability: not checked (an earlier step failed)

- Base: `1b32274d37ef4dc97d4639fb1e8d9793aab734c8`
- Head: `09ca8cccd5ddec6dd10a6a857ed41c4b062b25c5`
- Implementer profiles: deepseek, glm, deepseek-free
- Judge: claude-judge, 0 call(s), prompt sha256 `-`

## Ladder

| Step | Name | Status | Seconds | Note |
|---|---|---|---|---|
| 0 | preconditions | failed | 1.9 | base staging@1b32274d37 contained; Feedback FB-005 (behaviour): A PATCH that changes a service's target answers 200 and stores the change; Feedback FB-006 (behaviour): Requests beyond the agent routes' key-check capacity are refused at once |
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

- [major, feedback] Feedback FB-005 (behaviour): A PATCH that changes a service's target answers 200 and stores the change: Read and reproduced with the same session pattern: the update path calls session.commit() inside the request session's begin() block (agent_services.py ~467) and then runs set_tenant_context (~473); SQLAlchemy 2.1 refuses a statement after that commit (InvalidRequestError: Can't operate on closed transaction inside context manager), so the route answers 500. The unit tests use a fake session whose commit() only counts.
- [major, feedback] Feedback FB-006 (behaviour): Requests beyond the agent routes' key-check capacity are refused at once: Ran with stubbed sessions: 20 concurrent unknown well-formed keys, 4 slots, 0.3 s per verify gave 0 answers 503 and 20 answers 401 in 1.57 s, so 16 waited for a slot. The capacity check (agent_principal.py ~161-165) happens before a database session is opened and two statements run, and the slot is taken later (internal.py ~94-97), so a burst passes the check and then waits.

## Fix unit

Fix unit 6 is created for these tasks:
- F-4975c7d2 Feedback FB-005 (behaviour): A PATCH that changes a service's target answers 200 and stores the c...
- F-24975456 Feedback FB-006 (behaviour): Requests beyond the agent routes' key-check capacity are refused at...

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
- `tests.unit.admin_api.test_agent_service_field_validation::test_C_2a3254e4_patch_refuses_bad_display_name_without_update[257_chars]` (task 1.4): not in the report

## Guard events

- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/services/agent_publishing.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.violation: apps/admin-api/src/admin_api/api/agent_services.py
- guard.test_tamper: tests/acceptance/openapi_snapshot.json
