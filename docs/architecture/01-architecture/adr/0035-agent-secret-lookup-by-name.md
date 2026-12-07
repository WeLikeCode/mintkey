# ADR-0035: Agent secret tools — lookup by name, a name filter on the list, owner id in the list, delete answers 404 the second time

## Status
Proposed — 2026-12-07

## Context
[ADR-0025](0025-agent-stored-secrets.md) gave agents four tools: `secret_put`, `secret_get`, `secret_list`, `secret_delete`. A first outside integration of the tools (issue #491, a client that uses Mintkey as the secret store of another system) found four gaps between how the tools are used and how they are shaped or described:

1. `secret_put` is keyed by `name`, but `secret_get` and `secret_delete` take only the `sec_` id. A client that stored a secret under a name and lost the id has to page `secret_list` and match names itself.
2. `secret_delete` is described as idempotent ("returns success for already-deleted secrets", "Idempotent"). The code answers `404 mintkey:secret_not_found` on the second call, because the ownership lookup runs before the delete. The text and the code disagree.
3. `secret_list` has no filter. Pages are ordered by the random UUID primary key, so finding one name means walking every page.
4. `secret_list` items carry no owner. When an operator shares two secrets of the same name from two different agents with one recipient, the recipient cannot tell them apart.

This ADR amends ADR-0025 on those four points. Nothing else in ADR-0025 changes: storage, encryption, audit events and payloads, scopes, sharing and the anti-enumeration rule of D5 stay as they are.

## Decision

### D1 — `secret_get` and `secret_delete` take exactly one of `secret_id` or `name`
- REST: `GET /v1/tools/secret_get` and `DELETE /v1/tools/secret_delete` accept the query parameters `secret_id` and `name`, both optional on the wire. JSON-RPC: the same two arguments.
- Exactly one MUST be given. An empty string counts as not given. Both, or neither: `422 mintkey:invalid_argument`. Authentication is checked first: no valid key is `401`, whatever the arguments.
- `name` resolves only among the CALLER'S OWN secrets, that is `(tenant_id, agent_id = caller, name)`. That key is unique (ADR-0025, Liquibase 027), so a name match is never ambiguous. A secret shared with the caller is read by `secret_id` only; asking for it by name answers exactly like a name that does not exist.
- A `name` that `secret_put` could never have stored (not `^[a-zA-Z0-9._-]{1,128}$`, for example a NUL byte, more than 128 characters, non-ASCII) cannot match: it is checked with the same pattern (shared with `secret_put`, not copied) before the database is touched, and answers like any other miss.
- No match: the same `404 mintkey:secret_not_found` body the id path already answers. A malformed `secret_id` keeps today's uniform 404.
- After the row is resolved the handler is the existing one: the same vault calls, the same audit events and payloads. By name changes how the row is found, not what happens to it.
- The JSON-RPC `inputSchema` of both tools has two optional properties, says "exactly one" in the description and drops `required`. It has NO top-level `oneOf`, `anyOf` or `allOf`: some LLM clients refuse such tool schemas. The MCP contract (`tools.yaml`) may express it with `oneOf`.

### D2 — `secret_delete` stays 404 on the second call; the texts are corrected
A `200` for an id that is not found would tell a client that holds a wrong id that its secret is gone, when it never touched it. ADR-0025 D5 already says "does not exist" and "not yours" are the same answer; the answer for both stays `404 secret_not_found`. So "idempotent" is replaced everywhere by what is true: deleting is safe to repeat, the second call changes nothing and answers `secret_not_found`. The texts that promised success are fixed together with this ADR: the `agent-secret-storage` spec (requirement and a new scenario), the handler docstring, the JSON-RPC description, the agent guides, `tools.yaml`, the endpoint coverage table and the e2e smoke step.

### D3 — `secret_list` gets an exact-match `name` filter
`name` limits the listing to secrets whose name equals the value, over owned and shared secrets. It combines with `after` and `limit`. An empty `name` means no filter. A `name` that does not match the `secret_put` pattern gives the empty page (`200`, no secrets), without a database query. The order (the UUID primary key) and the cursor do not change. Because the owned and the shared set can both hold a name, a filtered page can have more than one item.

### D4 — `secret_list` items carry `owner_agent_id`
Each item gets `owner_agent_id`, the `agent_` wire form of the agent that owns the secret. For an owned item it is the caller. For a shared item it is the owner, so two shared secrets with the same name can be told apart. This is an explicit decision: a grantee may learn which agent owns a secret shared with it. `tenant_id` is NOT added: an agent has exactly one tenant, and it is its own. The operator listing already returns both ids and does not change.

## Consequences

### Positive
- A client can store, read and delete by the one key it chose, without listing.
- The contract text matches the behaviour of delete.
- Distinct shared secrets with the same name are distinguishable.

### Costs
- One more way to call two tools; one more query shape in each handler.
- `secret_get`/`secret_delete` clients that send neither argument get `422 invalid_argument` where FastAPI used to answer its own `422` body for a missing required `secret_id`. The status is the same, the body is Mintkey's.
- Over JSON-RPC, a `secret_get`/`secret_delete` call with no identifier now answers `invalid_argument` (the REST answer) where the synthetic error said `invalid_params`; a `secret_id` or `name` that is not a string answers `422 invalid_argument` and calls nothing.
- A second `secret_delete` is still an error to a client that treats any 4xx as a failure; it has to read `secret_not_found` as "nothing left to delete".

### Risks
| Risk | Severity | Mitigation |
|---|---|---|
| By-name lookup leaks another agent's secret or its existence | High | The lookup filters on name, the caller's `agent_id` and `tenant_id` and does not mention `agent_secret_grants`. Unit tests, which fake the database, assert the SQL text and the bound values, that the tenant context is set before the lookup, and that a shared secret by name answers like a missing one; the behaviour on a real Postgres is checked by the e2e smoke step and by RLS (ADR-0008), not by these tests |
| A name travels in the URL query, so it can appear in access logs and spans, as `secret_id` already does | Low | The secret's value is never in the URL. Guides tell agents not to put sensitive text in a secret's name |
| `owner_agent_id` exposes an agent id to a grantee | Low | Decided in D4; the grantee can already read the value; ids are not credentials |

## Alternatives Considered

| Alternative | Why Rejected |
|---|---|
| A separate `GET /v1/tools/secret_lookup?name=` | One more tool and endpoint for what one optional argument does; ADR-0025 keeps the surface at four tools |
| Resolve `name` among every secret visible to the caller, owned and shared | Two visible secrets can share a name; a precedence rule would be hidden behaviour, and a delete by name could then mean a secret that is not the caller's |
| `200` for a delete of an unknown id | Tells a client with a wrong id that its secret is gone (D2) |
| Order the list by `(name, id)` | Changes the cursor and every client that stores one; the filter solves the need |
| Add `tenant_id` to the list items | An agent has exactly one tenant; the field would carry no information |

## Amends
- ADR-0025 D4/D5 and the tool surface it defines: `secret_get` and `secret_delete` accept `name`; `secret_list` accepts `name` and returns `owner_agent_id`; the delete is safe to repeat but is not idempotent in status (`404` the second time).
