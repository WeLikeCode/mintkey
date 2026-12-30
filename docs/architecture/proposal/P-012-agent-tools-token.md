# P‑012: A short-lived token for the agent's own tools (`/v1/tools/*`)

## Status
Open — 2026-12-07. No code is written for this proposal. It answers item 6 of issue #491 and is tracked as [OQ‑027](../01-architecture/open-questions.md).

## Question
Should an agent be able to exchange its long-lived `mk_agent_` API key for a short-lived token that the MCP server accepts on a limited set of `/v1/tools/*` calls, so a process that only needs, for example, to read one secret does not have to hold the long-lived key?

## Context

Today the agent's own tools (`secret_put`, `secret_get`, `secret_list`, `secret_delete`, and the rest of `/v1/tools/*` that are not brokered calls) are authenticated by the long-lived agent key alone (`Authorization: Bearer mk_agent_…` or `X-API-Key`). The MCP server asks admin-api whether the key is valid on every request. There is no narrower credential.

Service access is different: `request_token` exchanges the agent key for a short-lived JWS Ed25519 token (default 10 minutes) whose audience is one service ([ADR‑0006](../01-architecture/adr/0006-token-format-and-binding.md)); the egress proxy verifies it and checks liveness so revocation takes effect within 5 s ([S‑OPS‑1](../01-architecture/03-quality-attributes.md)).

The asymmetry has a cost when an agent starts child processes. The only way to let a child read one secret is to hand it the long-lived key, which also lets it write and delete every secret the agent owns, call every other tool, and keep working until the key is revoked.

[ADR‑0025](../01-architecture/adr/0025-agent-stored-secrets.md) considered a token for secrets and rejected it, in two places:
- **D8**: the secret scopes (`write:secrets`, `read:secrets`, `delete:secrets`) are "MCP-server internal authorization scopes, not brokered JWT scopes (agent secrets do not ride `request_token` / brokered JWTs)".
- **Alternatives Considered**: "Brokered JWT for secret access — No downstream proxy in path; a secrets pseudo-service adds enumeration risk."

The rejected alternative was a pseudo-service in the `services` table that agents would obtain through `request_token`. That reason does not apply to a token with its own audience and no service row, but D8 would still have to be amended by a new ADR, because it says secrets do not use tokens at all.

Quality-attribute scenarios touched: S‑SEC‑3 (bounded blast radius), S‑OPS‑1 (revocation in seconds), S‑SEC‑1 (no credential in telemetry).

## Forces
- A leaked token should be able to do less than a leaked key, and for less time.
- Revoking the agent key (or the agent) must stop its tokens, within the S‑OPS‑1 window.
- The token must not be accepted by the egress proxy or the SSH bastion, and a service token must not be accepted by the tools.
- No new infrastructure (ADR‑0010 principle); reuse the broker's signing key and JWKS.
- The MCP server currently makes one admin-api call per request to judge a key; a token path should not make that worse.
- Tool arguments stay the agent's own: tenant and agent identity come from the token, never from arguments.

## Options

### Option A — No token; keep the agent key as the only credential
Document that child processes should receive only the secrets they need (read by the parent, passed on), not the key.

**Pros**: nothing to build. **Cons**: the parent must read and pass every secret; there is no way to hand over "read this one secret later"; the long-lived key stays in the parent only, which is the current model.
**Cost**: none.

### Option B — A separate token class for the agent's own tools (sketch)
A new tool and REST path (name open, for example `mintkey_request_tools_token` / `POST /v1/tools/request_tools_token`) authenticated by the agent key. It returns a JWS Ed25519 token signed by the broker with:
- `iss = "mintkey/broker"`, `sub` = the agent, `tnt` = the tenant, `jti`, `iat`, `exp`;
- `aud = "mintkey/agent-tools"`, a fixed audience that is not a `svc_` id and has no row in `services`, so service discovery never lists it and the proxy, which expects a service audience, rejects it;
- `scope` = a list of tool names the caller asked for, for example `["secret_get"]`; the MCP server accepts a call only when the tool is in the list. The agent may ask for any subset of the tools it is allowed to call, never more (its role still applies).

**What it may do.** A subset of the agent's own tools, named at issue time. Not `request_token`, not the tool that issues tools tokens (no token from a token), not any operator surface.

**TTL.** Same order as service tokens: default 10 minutes, with a configurable ceiling. Short enough that expiry is the main control, long enough for a task. No refresh: the agent key mints a new one.

**Revocation.** Two layers, to be chosen (see open questions). (1) The token expires. (2) For S‑OPS‑1, revoking the agent key or the agent must stop its tokens within 5 s: either the MCP server checks the agent's state on each token call (one admin-api call, the same cost as today's key check, with `sub` instead of the key), or the revocation channel of [ADR‑0006](../01-architecture/adr/0006-token-format-and-binding.md) (revocation sets by `agent_id` and `jti`, transport ADR‑0010), which today reaches the proxy, also reaches the MCP server.

**Audience separation.** The tools path verifies `aud = "mintkey/agent-tools"` and rejects every other audience; the proxy and the SSH bastion keep rejecting it because it has no service audience. `kid` and JWKS are shared with the broker ([ADR‑0016.2](../01-architecture/adr/0016-round-2-corrections.md)).

**Acceptance.** `Authorization: Bearer <jwt>` is accepted on `/v1/tools/*` and on `/mcp` next to the `mk_agent_` key; the middleware tells them apart by prefix.

**Pros**: a child holds a credential limited in tools and time; reuses the broker signing key. **Cons**: a second credential path in the middleware; a new audience and scope vocabulary to maintain; revocation needs a decision; an amendment to ADR‑0025 D8.
**Cost**: one tool or endpoint, a middleware change, JWT verification against the broker's JWKS in the MCP server (it verifies no JWT today), tests, an ADR.

### Option C — Per-secret or per-name constraints inside the token
Option B plus claims such as `secrets: ["db-password"]` so a token can read one named secret.

**Pros**: the smallest useful credential. **Cons**: needs the lookup by name (ADR‑0035) and a constraint language the handlers must enforce on every path; more surface to get wrong. Better as a follow-up to B than a first step.
**Cost**: B plus per-handler enforcement.

## Recommendation
Option B in a later phase, without the per-name constraints of C; until then Option A. The tool-level scope and a separate audience already remove the largest part of the exposure, and they fit the existing token machinery. Choose the revocation layer before an ADR is written (open question 1).

## Open questions
- **P12‑Q1** Revocation: per-call agent-state check, or the ADR‑0006 revocation channel? The first is simple and costs one admin-api call per token call; the second keeps the call local but needs the MCP server to subscribe.
- **P12‑Q2** Should a token be able to name an upper bound on how many calls it may make, reusing the budget counters (ADR‑0030)?
- **P12‑Q3** Should the scope be `tools:<name>` strings in the standard `scope` claim, or a dedicated claim?
- **P12‑Q4** Does the MCP JSON-RPC endpoint (`/mcp`) accept the token as well, or only the REST paths?

## What this does not solve
- A token that leaks is usable until it expires, within its scope. Short TTL reduces the window, it does not remove it.
- The process that mints tokens still holds the long-lived key; a compromise of that process is unchanged.
- It does not scope a token to one secret (Option C) or to one tenant resource other than the agent's own.
- It does not change sharing, which stays operator-managed, or the operator surfaces.
- It does not protect a secret's plaintext once a holder has read it.

## Implications if accepted
- A new ADR that amends ADR‑0025 D8 (secrets then may use a token) and ADR‑0006 (a second audience class).
- New tool or endpoint, a middleware branch, and JWKS verification in the MCP server.
- `agent-tools.openapi.yaml` and `tools.yaml` gain the new path or tool; the agent guides gain a section.
- A contract version bump.

## Related
- [ADR‑0025](../01-architecture/adr/0025-agent-stored-secrets.md) — D8 and the alternative it rejected.
- [ADR‑0035](../01-architecture/adr/0035-agent-secret-lookup-by-name.md) — lookup by name (needed for Option C).
- [ADR‑0006](../01-architecture/adr/0006-token-format-and-binding.md) — token format and claims.
- [ADR‑0016](../01-architecture/adr/0016-round-2-corrections.md) — JWKS force-refresh on unknown `kid` (16.2).
- [ADR‑0030](../01-architecture/adr/0030-agent-budgets.md) — budgets (P12‑Q2).
- [S‑OPS‑1](../01-architecture/03-quality-attributes.md) — revoke an agent in seconds.
