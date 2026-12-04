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
| Q-003 | open | 4.1 | technical | apps/admin-ui/tests/test_services_governance.test.ts:22 — the signed-request mock removes signedFetch that apiWrite requires |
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

---

## Q-003: apps/admin-ui/tests/test_services_governance.test.ts:22 — the signed-request mock removes signedFetch that apiWrite requires

- **Status:** answered
- **Escalated by:** the delegate (claude-fable-5-1 via claude-code): the answer would unfreeze apps/admin-ui/tests/test_services_governance.test.ts of task 4.1 (delegate.unfreeze is false)
- **Blocking tasks:** 4.1
- **Kind:** technical
- **Asked:** 2026-12-03T23:44Z by deepseek, run r-20261203T2139Z-28d7, task 4.1

### Context
The scenario and requirement say the transferOwnership handler on POST calls apiWrite with the operator session, and the test supplies OPERATOR with a sessionToken to exercise that path. But the test's vi.mock("../src/lib/signed-request.js", () => ({ buildSignedRequest: ... })) replaces the entire module, so signedFetch is undefined. apiWrite then throws "No signedFetch export is defined on the signed-request.js mock" at src/lib/api-client.ts:239 before any fetch, so no implementation that calls apiWrite with operatorOpts can pass this red test. Existing resources tests avoid this by mocking both exports or by omitting sessionToken.

Harness note: the red tests and test-support files of this task are frozen. To let the next green change `apps/admin-ui/tests/test_services_governance.test.ts`, set **Status** to `accepted` or `answered` to take option 1, which names the file, or write an answer that names its path or run `l4 questions accept Q-NNN --unit admin-ui-agent-governance`, then commit and push. An ignore file is never unfrozen by an answer, whatever it says. An answer that does not name the file leaves it frozen, and an answer edited after a run has used it counts as an override and unfreezes nothing.

### Options
1. Edit `apps/admin-ui/tests/test_services_governance.test.ts`: replace the `vi.mock("../src/lib/signed-request.js", () => ({ buildSignedRequest: vi.fn().mockResolvedValue("fake.jwt"), }))` factory with `vi.mock("../src/lib/signed-request.js", async (importOriginal) => { const actual = await importOriginal<typeof import("../src/lib/signed-request.js")>(); return { ...actual, buildSignedRequest: vi.fn().mockResolvedValue("fake.jwt") }; });` so the real signedFetch stays defined and uses the stubbed signer.
2. Edit `apps/admin-ui/tests/test_services_governance.test.ts`: add `signedFetch: vi.fn(async (url: string, init?: RequestInit) => fetch(url, init)),` to the existing mock factory so apiWrite's transport is stubbed while the signer stays mocked.

### Clarifier suggestion
Edit `apps/admin-ui/tests/test_services_governance.test.ts`: replace the `vi.mock("../src/lib/signed-request.js", () => ({ buildSignedRequest: vi.fn().mockResolvedValue("fake.jwt"), }))` factory with `vi.mock("../src/lib/signed-request.js", async (importOriginal) => { const actual = await importOriginal<typeof import("../src/lib/signed-request.js")>(); return { ...actual, buildSignedRequest: vi.fn().mockResolvedValue("fake.jwt") }; });` so the real signedFetch stays defined and uses the stubbed signer.

### Answer
<!-- write below this line -->
Take option 1: edit apps/admin-ui/tests/test_services_governance.test.ts and replace the vi.mock factory of ../src/lib/signed-request.js with one that keeps the real module (importOriginal) and stubs only buildSignedRequest, so the real signedFetch stays defined and uses the stubbed signer. That is what the test's own comment says it means ("stub the signer so no key file is read and the global fetch mock only sees the API call"); as written the mock has no signedFetch, so apiWrite fails before any fetch. Change nothing else in the file. Answered by the repository owner's delegate.
