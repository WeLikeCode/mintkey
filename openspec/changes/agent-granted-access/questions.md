# Questions — agent-granted-access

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
| Q-001 | answered | 1.1, 2.1, 2.2, 3.1, 4.1, 5.1 | ambiguous | Should a publisher be able to look up agents of its tenant by name? Recommendation: no in this chan… |
| Q-002 | open | 1.1, 2.1, 2.2, 3.1, 4.1, 5.1 | ambiguous | Should an owner be able to shorten or extend a live grant without revoking it? Recommendation: no; … |
<!-- l4:index:end -->

---

## Q-001: Should a publisher be able to look up agents of its tenant by name? Recommendation: no in this chan…

- **Status:** answered
- **Answered by:** the delegate (claude-fable-5-1 via claude-code)
- **Blocking tasks:** 1.1, 2.1, 2.2, 3.1, 4.1, 5.1
- **Kind:** ambiguous
- **Asked:** intake (open questions in design.md)

### Context
Should a publisher be able to look up agents of its tenant by name? Recommendation: no in this change; the access
request flow gives the requester's id, and a directory would show every agent of the tenant to every publisher.

Listed under "Open questions" in design.md.
Open-question-hash: 60f05b98c33435f8

### Answer
<!-- write below this line -->
No. This change gives a publisher no way to look up agents of its tenant by name, and no agent directory route or tool is added. The proposal lists a directory of agents as out of scope, and design decision D7 states that there is no tool that lists agents: a publisher learns grantee ids from access requests (the later agent-access-requests change) or from an operator. Implement only the three routes and three tools the specification names, with agent_id taken as an agent_ wire id checked by require_grant_target. A name-based lookup, if ever wanted, is a separate change with its own proposal.
---

## Q-002: Should an owner be able to shorten or extend a live grant without revoking it? Recommendation: no; …

- **Status:** open
- **Blocking tasks:** 1.1, 2.1, 2.2, 3.1, 4.1, 5.1
- **Kind:** ambiguous
- **Asked:** intake (open questions in design.md)

### Context
Should an owner be able to shorten or extend a live grant without revoking it? Recommendation: no; revoke and grant again
keeps every change audited and reaching the proxy.

Listed under "Open questions" in design.md.
Open-question-hash: 5e0d203ddf8b9900

### Answer
<!-- write below this line -->
