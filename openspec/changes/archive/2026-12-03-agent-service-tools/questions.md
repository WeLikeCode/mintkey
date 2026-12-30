# Questions — agent-service-tools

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
| Q-001 | answered | 2.1 | technical | apps/mcp-server/tests/test_service_publishing_tools.py:570 (also 496, 502, 530, 538, 546): REST POST calls send no agent key yet expect forwarding |
<!-- l4:index:end -->

---

## Q-001: apps/mcp-server/tests/test_service_publishing_tools.py:570 (also 496, 502, 530, 538, 546): REST POST calls send no agent key yet expect forwarding

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze apps/mcp-server/tests/test_service_publishing_tools.py of task 2.1 (delegate.unfreeze is false)
- **Blocking tasks:** 2.1
- **Kind:** technical
- **Asked:** 2026-12-03T00:25Z by deepseek-free, run r-20261202T2203Z-13e5, task 2.1

### Context
The frozen test calls /v1/tools/service_update and /v1/tools/service_set_credential with json=... and no Authorization or X-API-Key header. test_C_01e2aba7_a_safe_id_is_forwarded then asserts the forward used api_key == "mk_agent_x" (line 583) and that bad arguments answer 422 rather than 401. There is no key on the request for the server to forward, and the spec says a REST tool request without an agent key answers 401 {"code":"mintkey:auth_required","title":"Agent key required"}; the task text also says REST calls carry Authorization: Bearer mk_agent_x. The implementation follows the spec (401 before role/arguments), so these three tests fail with 401 while every other test passes.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `apps/mcp-server/tests/test_service_publishing_tools.py`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit agent-service-tools`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `apps/mcp-server/tests/test_service_publishing_tools.py`: add `headers={"Authorization": f"Bearer {_AGENT_KEY}"}` to the `_send(...)` POST calls at lines 496, 502, 530, 538, 546 and 570 (the credential detail test and the two update/create bad-argument tests), so the publisher context and the caller's key are present as the task text and the spec require.

### Clarifier suggestion
Edit `apps/mcp-server/tests/test_service_publishing_tools.py`: add `headers={"Authorization": f"Bearer {_AGENT_KEY}"}` to the `_send(...)` POST calls at lines 496, 502, 530, 538, 546 and 570 (the credential detail test and the two update/create bad-argument tests), so the publisher context and the caller's key are present as the task text and the spec require.

### Answer
<!-- write below this line -->
Take option 1: edit apps/mcp-server/tests/test_service_publishing_tools.py so that the six `_send(...)` POST calls to /v1/tools/service_update and /v1/tools/service_set_credential (lines 496, 502, 530, 538, 546 and 570) pass `headers={"Authorization": f"Bearer {_AGENT_KEY}"}`. As written they send no agent key, while the spec answers 401 mintkey:auth_required for a REST tool request without one and the tests expect 200 or 422 and assert that the key was forwarded. Change only those calls; keep every assertion. Answered by the repository owner's delegate.
