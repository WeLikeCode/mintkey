# Questions — agent-service-routes-fix-6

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
| Q-001 | answered | 1.2 | ambiguous | Task 1.2 (red) left a clause of C-69f40519 unasserted: requests within the capacity answer 401 mintkey:auth_required as now |
<!-- l4:index:end -->

---

## Q-001: Task 1.2 (red) left a clause of C-69f40519 unasserted: requests within the capacity answer 401 mintkey:auth_required as now

- **Status:** answered
- **Answered by:** the delegate (claude-fable-5-1 via claude-code)
- **Blocking tasks:** 1.2
- **Kind:** ambiguous
- **Asked:** 2026-12-02T20:27Z by deepseek, run r-20261202T1939Z-74d1, task 1.2
- **Criteria:** C-69f40519 (agent-service-credential › Requests beyond the agent routes' key-check capacity are refused at once — feedback FB-006 › Requests beyond the agent routes' key-check capacity are refused at once)

### Context
The red step of task 1.2 did not assert this clause of C-69f40519, and listed it in `unasserted`:

> requests within the capacity answer 401 mintkey:auth_required as now

Its reason: The admitted requests are well-formed but unknown keys, and the shared key check answers 401 mintkey:invalid_agent_key (internal.INVALID_KEY_RESPONSE), pinned by test_C_9a0d1912 and test_C_5861b2ec. Asserting mintkey:auth_required would contradict that existing beha[cut by L4: 63 characters removed]

The step was not kept. Answer with what the clause means for this task: the value or behaviour the code must have, or that it stays unasserted. The next step of the task reads the answer, and the judge checks the code against it.

### Answer
<!-- write below this line -->
The clause means that a request admitted within the capacity keeps today's behaviour unchanged: it goes through the shared key check and is refused with a 401, and this task changes nothing about that answer. The exact code name in the feedback text is a misstatement of what "as now" is. Today, and in the agent-principal specification, a well-formed but unknown key answers 401 with the invalid-key body re-keyed by agent_error_body, code mintkey:invalid_agent_key and title Invalid agent key; 401 mintkey:auth_required is the answer only for a request with no usable Bearer mk_agent_ header or a bearer of the wrong shape, which never reaches the capacity check. The code must therefore not be changed to answer mintkey:auth_required for an admitted unknown key, since that would contradict the agent-principal requirement "An agent key yields a principal" and its rejected-keys scenario. The red test may assert the clause as: every request that found a free slot answered 401 (not 503) with code mintkey:invalid_agent_key, exactly as before the fix; it must not assert mintkey:auth_required for those requests. If the step prefers to leave the clause unasserted, that is acceptable too, because the existing tests of the agent-principal unit already pin the within-capacity 401.
