# Questions — admin-ui-agent-governance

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
| Q-001 | answered | 1.1, 1.2, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1 | ambiguous | Should the operator's grant form accept an expiry? Recommendation: yes, in a follow-up, now that th… |
| Q-002 | answered | 1.1, 1.2, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1 | ambiguous | Should the transfer form offer a list of active publishers? Recommendation: yes, with the role filt… |
<!-- l4:index:end -->

---

## Q-001: Should the operator's grant form accept an expiry? Recommendation: yes, in a follow-up, now that th…

- **Status:** answered
- **Answered by:** the delegate (claude-fable-5-1 via claude-code)
- **Blocking tasks:** 1.1, 1.2, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1
- **Kind:** ambiguous
- **Asked:** intake (open questions in design.md)

### Context
Should the operator's grant form accept an expiry? Recommendation: yes, in a follow-up, now that the API takes it.

Listed under "Open questions" in design.md.
Open-question-hash: f4352b32de1628d8

### Answer
<!-- write below this line -->
No, not in this change. The proposal lists an expiry on the operator's grant form under Out of scope, and the permissions requirement only adds expires_at, expired, grantor_type, grantor_id, grantor, expiry and expiry_state as read-only columns and show fields, the two agent filters and the decorateGrantRecord call; it says nothing about the new or edit form. Leave the existing new action and editProperties of the permissions resource as they are (agent_id, service_id, action, constraints) and do not add an expires_at or ttl_seconds input. Taking an expiry on the grant form is a separate follow-up change, as the design's open question recommends.
---

## Q-002: Should the transfer form offer a list of active publishers? Recommendation: yes, with the role filt…

- **Status:** answered
- **Answered by:** the delegate (claude-fable-5-1 via claude-code)
- **Blocking tasks:** 1.1, 1.2, 2.1, 3.1, 4.1, 5.1, 6.1, 7.1
- **Kind:** ambiguous
- **Asked:** intake (open questions in design.md)

### Context
Should the transfer form offer a list of active publishers? Recommendation: yes, with the role filter of the agents list.

Listed under "Open questions" in design.md.
Open-question-hash: d8cf5f858ec8de4f

### Answer
<!-- write below this line -->
No, not in this change. The proposal lists a picker for the new owner under Out of scope (the form takes an id), and design decision D7 says the new owner is typed: the transfer form takes an agent id, empty or operators makes the service operator-owned, admin-api checks that the target is an active publisher, and the form shows the refusal reason in words through governanceErrorMessage. The spec accordingly gives transferOwnership a PayloadActionForm with custom.fields of exactly one text field to_agent_id, and PayloadActionForm renders one text input per field. Do not add a list, dropdown or lookup of active publishers, and do not add a read of the agents list to the transfer action. A picker built on the agents list's role filter is a separate follow-up change, as the design's open question recommends.
