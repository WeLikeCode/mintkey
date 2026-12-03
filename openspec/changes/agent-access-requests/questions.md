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
