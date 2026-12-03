# Questions — agent-access-requests

<!-- l4:questions v1
How to answer: write under "### Answer" and set **Status** to `answered`.
To accept the clarifier's suggestion as-is, set **Status** to `accepted`.
Status values: open · answered · accepted · answered-by-clarifier · dismissed · superseded
Kind values: technical · product · ambiguous · verdict · harness. For a `verdict` question, start the answer with `accept` or
`reject`, then give your reason; for a `harness` question, with `accept` or `retry`.
Do not change question IDs. Commit and push to the l4/… branch to resume the run. -->

<!-- l4:index:start -->
| ID | Status | Blocking | Kind | Question |
|----|--------|----------|------|----------|
| Q-001 | answered | 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1 | ambiguous | Scenarios "the contract lists the tools" and "the contract lists the tools" conflict |
| Q-002 | answered | 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1 | ambiguous | Scenarios "the contract lists them" and "the contract lists it" conflict |
| Q-003 | answered | 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1 | ambiguous | Scenarios "the contract lists them" and "the contract lists them" conflict |
| Q-004 | answered | 1.1 | technical | tests/architecture/test_rls_coverage.py: the red test requires changing this frozen test file |
| Q-005 | answered | 1.1 | technical | tests/unit/admin_api/test_access_requests_migration.py:510 needs tests/architecture/test_rls_coverage.py unfrozen to add "service_access_requests" |
| Q-006 | answered | 3.2 | technical | tests/unit/admin_api/test_access_requests_decide.py:817 — blocked_grants can never reach 0 |
| Q-007 | answered | 4.3 | technical | tests/unit/admin_api/test_access_requests_isolation.py:266 — the snapshot fixture lacks the access_requests entry task 4.3 authorises adding |
| Q-008 | answered | 5.1 | technical | apps/mcp-server/tests/test_jsonrpc.py:329 — test_tools_list_tool_names asserts a consumer has exactly the old ten tools |
| Q-009 | answered | 5.1 | technical | tests/unit/admin_api/test_access_requests_decide.py:817 — blocked_grants assertion makes the gate fail (Q-006 answer not applied) |
| Q-010 | answered | none | verdict | Criterion C-dc1b1546 (agent-access-request-routes › The operator request routes › list and get): accept as satisfied? |
<!-- l4:index:end -->

---

## Q-001: Scenarios "the contract lists the tools" and "the contract lists the tools" conflict

- **Status:** answered
- **Blocking tasks:** 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1
- **Kind:** ambiguous
- **Asked:** intake lint (L4-ODD-004)
- **Criteria:** C-00c1d2bc (agent-access-request-routes › The request tools reach the routes with the caller's key › the contract lists the tools), C-9af8d1c4 (agent-service-tools › The contract lists the four tools › the contract lists the tools)

### Context
These two scenarios have the same GIVEN and WHEN and different THEN, so the implementer cannot satisfy both.
- agent-access-request-routes › The request tools reach the routes with the caller's key › the contract lists the tools (specs/agent-access-request-routes/spec.md:171)
  WHEN `tools.yaml` is loaded
  THEN the five tools have the roles above and each `input_schema.properties` has the keys of its `TOOLS` entry
- agent-service-tools › The contract lists the four tools › the contract lists the tools (openspec/specs/agent-service-tools/spec.md:73)
  WHEN `tools.yaml` is loaded
  THEN the four tools have `x-mintkey-role` `publisher`, and each `input_schema.properties` has the keys of its `TOOLS`
Which behaviour is wanted? Answer below and set Status to answered. If one scenario is wrong, delete it from the spec on this unit branch in the same commit; a change on the base branch does not reach this unit.

### Answer
<!-- write below this line -->
Both scenarios hold; they do not conflict. Each checks different entries of the same file: this change's scenario checks its five access-request tools, and the agent-service-tools scenario checks the four service tools that are already in tools.yaml. After this change tools.yaml lists all nine tools, each with its own role and input schema. Keep both scenarios unchanged; nothing is deleted. Answered by the repository owner's delegate.
---

## Q-002: Scenarios "the contract lists them" and "the contract lists it" conflict

- **Status:** answered
- **Blocking tasks:** 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1
- **Kind:** ambiguous
- **Asked:** intake lint (L4-ODD-004)
- **Criteria:** C-35009e1e (agent-access-requests › The audit contract lists the request events › the contract lists them), C-c66906b5 (agent-principal › The contract lists the denied-operation event › the contract lists it)

### Context
These two scenarios have the same GIVEN and WHEN and different THEN, so the implementer cannot satisfy both.
- agent-access-requests › The audit contract lists the request events › the contract lists them (specs/agent-access-requests/spec.md:48)
  WHEN the schema is loaded as JSON
  THEN the five definitions exist with exactly those payload properties and `additionalProperties` false, each type is
- agent-principal › The contract lists the denied-operation event › the contract lists it (openspec/specs/agent-principal/spec.md:138)
  WHEN the schema is loaded as JSON
  THEN the definition has the payload properties and constraints above, `agent.operation.denied` is a key of
Which behaviour is wanted? Answer below and set Status to answered. If one scenario is wrong, delete it from the spec on this unit branch in the same commit; a change on the base branch does not reach this unit.

### Answer
<!-- write below this line -->
Both scenarios hold; they do not conflict. Each checks different definitions in the same audit-event schema: this change's scenario checks its five access-request event definitions, and the agent-principal scenario checks the agent.operation.denied definition that is already there. After this change the schema holds all of them. Keep both scenarios unchanged; nothing is deleted. Answered by the repository owner's delegate.
---

## Q-003: Scenarios "the contract lists them" and "the contract lists them" conflict

- **Status:** answered
- **Blocking tasks:** 1.1, 2.1, 3.1, 3.2, 4.1, 4.2, 4.3, 5.1
- **Kind:** ambiguous
- **Asked:** intake lint (L4-ODD-004)
- **Criteria:** C-35009e1e (agent-access-requests › The audit contract lists the request events › the contract lists them), C-e79dc506 (agent-service-credential › The new events are in the audit contract › the contract lists them)

### Context
These two scenarios have the same GIVEN and WHEN and different THEN, so the implementer cannot satisfy both.
- agent-access-requests › The audit contract lists the request events › the contract lists them (specs/agent-access-requests/spec.md:48)
  WHEN the schema is loaded as JSON
  THEN the five definitions exist with exactly those payload properties and `additionalProperties` false, each type is
- agent-service-credential › The new events are in the audit contract › the contract lists them (openspec/specs/agent-service-credential/spec.md:59)
  WHEN the schema is loaded as JSON
  THEN the two definitions, their mapping and `oneOf` entries exist with those keys; `owner_agent_id` is a property of
Which behaviour is wanted? Answer below and set Status to answered. If one scenario is wrong, delete it from the spec on this unit branch in the same commit; a change on the base branch does not reach this unit.

### Answer
<!-- write below this line -->
Both scenarios hold; they do not conflict. Each checks different definitions in the same audit-event schema: this change's scenario checks its five access-request event definitions, and the agent-service-credential scenario checks the two service credential event definitions and owner_agent_id that are already there. After this change the schema holds all of them. Keep both scenarios unchanged; nothing is deleted. Answered by the repository owner's delegate.

---

## Q-004: tests/architecture/test_rls_coverage.py: the red test requires changing this frozen test file

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze tests/architecture/test_rls_coverage.py of task 1.1 (delegate.unfreeze is false)
- **Blocking tasks:** 1.1
- **Kind:** technical
- **Asked:** 2026-12-03T10:29Z by deepseek, run r-20261203T0951Z-e5c5, task 1.1

### Context
test_C_dc862764_mirror_and_rls_list_know_the_table in tests/unit/admin_api/test_access_requests_migration.py (line 461) asserts that `"service_access_requests"` is a member of `TENANT_SCOPED` in tests/architecture/test_rls_coverage.py. Task 1.1 explicitly says to add it there, and the spec's scenario says the text of the RLS test lists it in TENANT_SCOPED. The green phase freezes test files, so I cannot make this edit; the previous attempt's edit was restored with `test path freeze`. The new table, its model, and the master include are already in place and every other test passes.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `tests/architecture/test_rls_coverage.py`, `tests/unit/admin_api/test_access_requests_migration.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `tests/architecture/test_rls_coverage.py`: add `"service_access_requests",` to the `TENANT_SCOPED` frozenset after `"budget_counters",`.
2. Keep tests/architecture/test_rls_coverage.py frozen and accept that test_C_dc862764 cannot pass in this step.

### Harness notes
Harness note: the previous attempt of this task was rejected: red tests still failing: tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_and_rls_list_know_the_table
E       AssertionError: tests/architecture/test_rls_coverage.py must list "service_access_requests" in TENANT_SCOPED
E       assert 'service_access_requests' in {'agent_secret_grants', 'agent_secrets', 'agents', 'audit_events', 'budget_counters', 'credentials', ...}
E        +  where {'agent_secret_grants', 'agent_secrets', 'agents', 'audit_events', 'budget_counters', 'credentials', ...} = _tenant_scoped_names('"""\nArchitecture test: RLS coverage on all tenant-scoped tables.\n\nSources:\n  - ADR-0008  (multi-tenancy row-level...
../../tests/unit/admin_api/test_access_requests_migration.py:461

### Clarifier suggestion
Edit `tests/architecture/test_rls_coverage.py`: add `"service_access_requests",` to the `TENANT_SCOPED` frozenset after `"budget_counters",`.

### Answer
<!-- write below this line -->
Take option 1: edit tests/architecture/test_rls_coverage.py and add "service_access_requests" to the TENANT_SCOPED set, after "budget_counters", as task 1.1 says (only the set changes). The new table is tenant-scoped, so the RLS coverage test must list it. Answered by the repository owner's delegate.

---

## Q-005: tests/unit/admin_api/test_access_requests_migration.py:510 needs tests/architecture/test_rls_coverage.py unfrozen to add "service_access_requests"

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze tests/architecture/test_rls_coverage.py of task 1.1 (delegate.unfreeze is false)
- **Blocking tasks:** 1.1
- **Kind:** technical
- **Asked:** 2026-12-03T12:03Z by deepseek-free, run r-20261203T1033Z-b2c9, task 1.1

### Context
test_C_dc862764_mirror_acceptance_tests_pass_for_the_table asserts that "service_access_requests" is a member of the TENANT_SCOPED frozenset parsed from tests/architecture/test_rls_coverage.py. Task 1.1 and the spec's scenario say to add it there, but the green phase freezes this pre-existing test file and restores the edit (the previous attempt was rejected with that assertion). Q-004 already answered this exact edit, but the answer was submitted after this run started, so the run ledger has no question.answered event for it and the file stayed frozen. The changelog, model and master include are ready; this one frozen-file edit is the only blocker. Please take option 1 so the answer is recorded and the file is unfrozen for the next green step.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `tests/architecture/test_rls_coverage.py`, `tests/unit/admin_api/test_access_requests_migration.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `tests/architecture/test_rls_coverage.py`: add `"service_access_requests",` to the `TENANT_SCOPED` frozenset after `"budget_counters",`.
2. Keep tests/architecture/test_rls_coverage.py frozen and accept that test_C_dc862764 cannot pass in this step.

### Harness notes
Harness note: the previous attempt of this task was rejected: red tests still failing: tests.unit.admin_api.test_access_requests_migration::test_C_dc862764_mirror_acceptance_tests_pass_for_the_table
E       AssertionError: tests/architecture/test_rls_coverage.py must list "service_access_requests" in TENANT_SCOPED
E       assert 'service_access_requests' in {'agent_secret_grants', 'agent_secrets', 'agents', 'audit_events', 'budget_counters', 'credentials', ...}
E        +  where {'agent_secret_grants', 'agent_secrets', 'agents', 'audit_events', 'budget_counters', 'credentials', ...} = _tenant_scoped_names('"""\nArchitecture test: RLS coverage on all tenant-scoped tables.\n\nSources:\n  - ADR-0008  (multi-tenancy row-level...
../../tests/unit/admin_api/test_access_requests_migration.py:510

### Clarifier suggestion
Edit `tests/architecture/test_rls_coverage.py`: add `"service_access_requests",` to the `TENANT_SCOPED` frozenset after `"budget_counters",`.

### Answer
<!-- write below this line -->
Take option 1: edit tests/architecture/test_rls_coverage.py and add "service_access_requests" to the TENANT_SCOPED set, after "budget_counters", as task 1.1 says (only the set changes), the same answer as Q-004. The new table is tenant-scoped, so the RLS coverage test must list it. Answered by the repository owner's delegate.

---

## Q-006: tests/unit/admin_api/test_access_requests_decide.py:817 — blocked_grants can never reach 0

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze tests/unit/admin_api/test_access_requests_decide.py of task 3.2 (delegate.unfreeze is false)
- **Blocking tasks:** 3.2
- **Kind:** technical
- **Asked:** 2026-12-03T15:00Z by deepseek, run r-20261203T1446Z-1435, task 3.2

### Context
The test builds `blocked_grants += len(grant_calls)` after calling the patched `_install_write_grant`, whose body appends to `calls` *before* raising the injected `GrantConflict` / `GrantExpiryError`. The spec and C-12d05c45 require `write_grant` to raise those two errors, so any correct implementation calls the fake twice and records 2; `blocked_grants == 0` is unreachable. C-12d05c45 only requires no UPDATE, no event and status pending in those cases, not that `write_grant` was never entered.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `tests/unit/admin_api/test_access_requests_decide.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `tests/unit/admin_api/test_access_requests_decide.py`: in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so `grant_calls` counts only returned grants and `blocked_grants == 0` holds.
2. Edit `tests/unit/admin_api/test_access_requests_decide.py`: stop adding `len(grant_calls)` for the injected GrantConflict and GrantExpiryError cases (count only the revoked-requester and other pre-grant refusals), leaving `_install_write_grant` unchanged.

### Clarifier suggestion
Edit `tests/unit/admin_api/test_access_requests_decide.py`: in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so `grant_calls` counts only returned grants and `blocked_grants == 0` holds.

### Answer
<!-- write below this line -->
Take option 1: edit tests/unit/admin_api/test_access_requests_decide.py and, in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so that `grant_calls` counts only grants that were written. The spec requires write_grant to raise GrantConflict and GrantExpiryError in the two blocked cases, so counting the call before the raise makes `blocked_grants == 0` unreachable. Only those two cases pass `exc=`; keep every assertion. Answered by the repository owner's delegate.

---

## Q-007: tests/unit/admin_api/test_access_requests_isolation.py:266 — the snapshot fixture lacks the access_requests entry task 4.3 authorises adding

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze tests/acceptance/openapi_snapshot.json of task 4.3 (delegate.unfreeze is false)
- **Blocking tasks:** 4.3
- **Kind:** technical
- **Asked:** 2026-12-03T18:39Z by deepseek, run r-20261203T1720Z-17a8, task 4.3

### Context
The red test asserts that tests/acceptance/openapi_snapshot.json maps "access_requests" to "/v1/tenants/{tenant_id}/access-requests", and task 4.3 plus design D7 authorise adding exactly that entry in this task. However, the green phase's test-path freeze restores any change to tests/acceptance/openapi_snapshot.json, so the assertion (and the parity test that compares the registered routers with the snapshot) cannot pass unless the fixture is unfrozen. main.py now imports and includes access_requests_router exactly once, and C-fde7e570 already passes; only this fixture edit is missing.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `tests/acceptance/openapi_snapshot.json`, `tests/unit/admin_api/test_access_requests_isolation.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `tests/acceptance/openapi_snapshot.json`: add `"access_requests": "/v1/tenants/{tenant_id}/access-requests"` as the first entry, before `"agent"`, changing no other line (design D7).

### Harness notes
Harness note: the previous attempt of this task was rejected: red tests still failing: tests.unit.admin_api.test_access_requests_isolation::test_C_ad633567_operator_request_router_is_registered_once
E       AssertionError: {'agent': '/v1/agent', 'agent_secrets': '/v1/tenants/{tenant_id}/agent-secrets', 'agents': '/v1/tenants/{tenant_id}/agents', 'api_keys': '/v1/tenants/{tenant_id}/agents/{agent_id}/api-keys', ...}
E       assert None == '/v1/tenants/{tenant_id}/access-requests'
E        +  where None = <built-in method get of dict object at 0x7f0f44476cc0>('access_requests')
E        +    where <built-in method get of dict object at 0x7f0f44476cc0> = {'agent': '/v1/agent', 'agent_secrets': '/v1/tenants/{tenant_id}/agent-sec
../../tests/unit/admin_api/test_access_requests_isolation.py:266

### Clarifier suggestion
Edit `tests/acceptance/openapi_snapshot.json`: add `"access_requests": "/v1/tenants/{tenant_id}/access-requests"` as the first entry, before `"agent"`, changing no other line (design D7).

### Answer
<!-- write below this line -->
Take option 1: edit tests/acceptance/openapi_snapshot.json and add the one entry "access_requests": "/v1/tenants/{tenant_id}/access-requests" before "agent", changing no other line, as task 4.3 and design D7 say. Answered by the repository owner's delegate.

---

## Q-008: apps/mcp-server/tests/test_jsonrpc.py:329 — test_tools_list_tool_names asserts a consumer has exactly the old ten tools

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze apps/mcp-server/tests/test_jsonrpc.py of task 5.1 (delegate.unfreeze is false)
- **Blocking tasks:** 5.1
- **Kind:** technical
- **Asked:** 2026-12-03T19:39Z by deepseek, run r-20261203T1843Z-4fc0, task 5.1

### Context
Scenario C-e864c534 (apps/mcp-server/tests/test_access_request_tools.py::test_C_e864c534_tools_list_equals_the_registry) requires a consumer tools/list to return 13 names: the ten base tools plus mintkey_request_access, mintkey_list_my_access_requests and mintkey_cancel_access_request, equal to roles.CONSUMER_TOOLS. The task text also says a context without a role is a consumer. apps/mcp-server/tests/test_jsonrpc.py::test_tools_list_tool_names (line 329) uses _FAKE_CTX, which has no role, yet asserts `names == expected` where `expected` is only the old ten tool names. Once TOOLS gains the three access-request tools, this pre-existing test fails while the red scenario passes; the two assertions have the same WHEN (a consumer calls tools/list) and different THEN. Both files are frozen in this GREEN step (the red-step ledger note also flags that this test would need updating or an explicit exemption). No workaround in src/ can satisfy both, because the role default is mandated to be consumer.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `apps/mcp-server/tests/test_access_request_tools.py`, `apps/mcp-server/tests/test_jsonrpc.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `apps/mcp-server/tests/test_jsonrpc.py`: in `test_tools_list_tool_names`, add `mintkey_request_access`, `mintkey_list_my_access_requests` and `mintkey_cancel_access_request` to the `expected` set so it asserts the 13 consumer names.
2. Exempt `apps/mcp-server/tests/test_jsonrpc.py::test_tools_list_tool_names` from this task's gate as superseded by C-e864c534.

### Clarifier suggestion
Edit `apps/mcp-server/tests/test_jsonrpc.py`: in `test_tools_list_tool_names`, add `mintkey_request_access`, `mintkey_list_my_access_requests` and `mintkey_cancel_access_request` to the `expected` set so it asserts the 13 consumer names.

### Answer
<!-- write below this line -->
Take option 1: edit apps/mcp-server/tests/test_jsonrpc.py and, in test_tools_list_tool_names, add mintkey_request_access, mintkey_list_my_access_requests and mintkey_cancel_access_request to the expected set, so it asserts the 13 consumer names. Every agent, a consumer included, gets the three access-request tools in this change, so the older test follows the new tool list; change nothing else in it. Answered by the repository owner's delegate.

---

## Q-009: tests/unit/admin_api/test_access_requests_decide.py:817 — blocked_grants assertion makes the gate fail (Q-006 answer not applied)

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze tests/unit/admin_api/test_access_requests_decide.py of task 5.1 (delegate.unfreeze is false)
- **Blocking tasks:** 5.1
- **Kind:** technical
- **Asked:** 2026-12-03T20:02Z by deepseek, run r-20261203T1945Z-c877, task 5.1

### Context
The gate command runs tests/unit/admin_api/test_access_requests_decide.py::test_C_12d05c45_approval_blocked_leaves_the_request_pending, which fails at line 817 with `assert 2 == 0`. The test's `_install_write_grant` helper appends to `grant_calls` before raising the injected GrantConflict/GrantExpiryError, so a correct implementation that lets `write_grant` raise those errors records 2 calls, while C-12d05c45 only requires no UPDATE, no event and status pending. Q-006 already answered this exact issue with option 1 below, but the frozen file still contains the old helper and is not in this step's unfrozen list. My task-5.1 changes do not touch this file.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `tests/unit/admin_api/test_access_requests_decide.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-access-requests`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `tests/unit/admin_api/test_access_requests_decide.py`: in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so `grant_calls` counts only returned grants and `blocked_grants == 0` holds.
2. Keep `tests/unit/admin_api/test_access_requests_decide.py` frozen and accept that `test_C_12d05c45_approval_blocked_leaves_the_request_pending` fails the gate for this step.

### Clarifier suggestion
Edit `tests/unit/admin_api/test_access_requests_decide.py`: in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so `grant_calls` counts only returned grants and `blocked_grants == 0` holds.

### Answer
<!-- write below this line -->
Take option 1: edit tests/unit/admin_api/test_access_requests_decide.py and, in `_install_write_grant`, move the `calls.append({...})` block below the `if exc is not None: raise exc` check, so that `grant_calls` counts only grants that were written and `blocked_grants == 0` holds, the same edit as Q-006 (task 3.2 ended without it). Keep every assertion. Answered by the repository owner's delegate.

---

## Q-010: Criterion C-dc1b1546 (agent-access-request-routes › The operator request routes › list and get): accept as satisfied?

- **Status:** answered
- **Answered by:** the delegate (claude-fable-5-1 via claude-code)
- **Blocking tasks:** none
- **Kind:** verdict
- **Asked:** round 2, verifier
- **Criteria:** C-dc1b1546 (agent-access-request-routes › The operator request routes › list and get)

### Context
Criterion C-dc1b1546 (agent-access-request-routes › The operator request routes › list and get) is needs human after round 2.

Scenario:
\- **WHEN** an operator lists with `?status=pending&owner_agent_id=<agent wire id>`, with `?status=weird`, with
  `?service_id=svc_xyz`, `?service_id=payments`, `?service_id=svc_` plus a valid body, `?status=all`, and gets an existing and an
  unknown request id
\- **THEN** `set_tenant_context` was called with the path's tenant before any statement; the first answers 200 with the
  views and the filters bound, then 422 `validation_failed`, 422 `invalid_id`, 422 `invalid_id`, 200 with the decoded
  service id bound, 200 with no status filter, 200 with the view and 404 `not_found`

Why: uncovered: the tests that trace it are inadequate or did not pass
Judge: pass
Tracing tests: tests.unit.admin_api.test_access_requests_operator_routes::test_C_dc1b1546_list_and_get (passed, red_assertion, inadequate)
Ignored tests: none

Answer `accept` if the criterion is satisfied as it stands, or `reject` and say why.
To set the check the fix must pass, end the reason with one sentence WHEN <the situation> THEN <the behaviour you expect>, with WHEN and THEN in capitals: it becomes a scenario of the fix unit. Without one, the fix is checked against the scenario above as it is written.

### Options
1. accept
2. reject: <reason>, then WHEN ... THEN ... to set the check

### Answer
<!-- write below this line -->
accept The criterion is satisfied. The list handler checks the status, service_id, requester_agent_id and owner_agent_id filters, then calls set_tenant_context(session, tenant_id) with the path's tenant and only then list_access_requests; the get handler decodes the areq id, calls set_tenant_context(session, tenant_id) and then get_access_request; set_tenant_context runs one statement binding the tenant id. The tracing test drives all eight calls of the scenario and asserts each answer and binding: 200 with the views and tenant, status pending and the decoded owner agent id bound; 422 validation_failed for status weird; 422 invalid_id with field service_id for svc_xyz and for the slug payments, with no service call; 200 with the svc wire id bound as service_ref for a decodable id; 200 with status None for all; 200 with the view and the decoded request id for a known id; 404 not_found for an unknown one. Its ordering helper checks only that a statement preceded each service call, and since the service functions are patched the only statement a handler can run is the one of set_tenant_context, which the code binds to the path tenant; the judge's minor remark concerns the strength of that helper, not a defect of the routes. The lint excerpt about an unused APIRouter import at line 12 does not match the current module, which imports APIRouter at line 19 and uses it at line 37.
