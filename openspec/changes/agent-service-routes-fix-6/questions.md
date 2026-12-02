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
| Q-001 | open | 1.2 | ambiguous | Task 1.2 (red) left a clause of C-69f40519 unasserted: requests within the capacity answer 401 mintkey:auth_required as now |
<!-- l4:index:end -->

---

## Q-001: Task 1.2 (red) left a clause of C-69f40519 unasserted: requests within the capacity answer 401 mintkey:auth_required as now

- **Status:** open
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
