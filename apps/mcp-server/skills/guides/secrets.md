# Guide: Agent-stored secrets

URI: `mintkey://guides/secrets` · also `mintkey_bootstrap(section="secrets-guide")`

Agent secrets are a **HashiCorp-Vault-KV-style** store for secrets that the
AGENT itself owns and must read back — a DB password, a service-account JSON, an
SSH private key. They are encrypted at rest and identified by a `sec_` wire ID
plus a human-readable `name` (ADR-0025).

## Agent-stored secrets vs. operator-managed service credentials — DON'T confuse them
| | Agent-stored secret (this guide) | Operator-managed service credential |
|---|---|---|
| Who supplied the plaintext | YOU (the agent) | the operator, at service registration |
| Can the agent read it back | YES — that's the whole point | NO — never visible to the agent |
| How accessed | `secret_get` returns the plaintext | injected by the proxy in-flight; you never see it |
| Tools | `secret_put/get/list/delete` | `mintkey_request_token` + proxy call |
| Needs `request_token`? | NO | YES |

Use `secret_put` ONLY for values your agent owns and needs to retrieve. Do NOT
put an upstream service's URL or credential in `secret_put` to "call it later" —
that is the proxy's job (`mintkey://guides/rest-api`). `secret_put` is config
the agent holds, not a way to reach operator-registered services.

## Where to call: `mcp_url`
The secret tools are served by the MCP server, on the base URL that
`mintkey_bootstrap` returns as `mcp_url` (`GET /v1/tools/bootstrap`, no key
needed; `http://localhost:8082` locally), NOT by the admin API (`:8080`). Read it
from the environment variable `MINTKEY_MCP_URL` in your client. Every REST path
below is `<mcp_url>/v1/tools/…`. The REST contract is
`docs/architecture/contracts/rest/agent-tools.openapi.yaml`.

## Authentication: your `mk_agent_` key directly — nothing else
Secret tools do NOT use brokered JWTs. Do NOT call `mintkey_request_token` for
them — there is no `read:secrets` action to request, and secrets are not in
`permission_grants`. Authorization is by ownership: you can always operate on
your OWN secrets, and READ secrets an operator shared with you. Send your
`Authorization: Bearer mk_agent_<key>` header; that's it.

## The 4 tools
| Tool | Who may call | REST endpoint | Notes |
|---|---|---|---|
| `secret_put` | owner | `POST /v1/tools/secret_put` | create (version=1) or overwrite (version++); both answer 200 |
| `secret_get` | owner or shared-with | `GET /v1/tools/secret_get?secret_id=sec_…` or `?name=…` | returns plaintext (query param, not path); give exactly one of `secret_id` / `name` |
| `secret_list` | owner or shared-with | `GET /v1/tools/secret_list[?name=…]` | metadata only, NO values; cursor paging; optional exact-match `name` filter |
| `secret_delete` | owner only | `DELETE /v1/tools/secret_delete?secret_id=sec_…` or `?name=…` | permanent; cascades share grants; safe to repeat: the 2nd call changes nothing and answers `404 secret_not_found` |

### Store (2-step total: just put — no token needed)
```json
{ "tool": "secret_put",
  "arguments": { "name": "db-password", "value": "s3cr3t",
                 "content_type": "text/plain" } }
// → { "secret_id": "sec_01HX...", "name": "db-password", "version": 1 }
```
`secret_put` answers 200 both when it creates and when it overwrites; `version: 1`
in the answer means it was created, a higher version means it overwrote.
### Read it back (by id, or by the name you stored it under)
```json
{ "tool": "secret_get", "arguments": { "secret_id": "sec_01HX..." } }
{ "tool": "secret_get", "arguments": { "name": "db-password" } }
// → { "secret_id":"sec_01HX...", "name":"db-password", "version":1,
//      "value":"s3cr3t", "access":"owner" }
```
Give EXACTLY ONE of `secret_id` / `name` (both, or neither, is `422 invalid_argument`).
A `name` finds only YOUR OWN secrets: a secret shared with you is read by
`secret_id`, and by name it answers `404 secret_not_found`, like a name that does
not exist.
### List (owned + shared, never values)
```json
{ "tool": "secret_list", "arguments": {} }
{ "tool": "secret_list", "arguments": { "name": "db-password" } }
// → { "secrets":[{ "secret_id":"sec_01HX...", "name":"db-password",
//        "version":1, "size_bytes":6, "access":"owner",
//        "owner_agent_id":"agent_01HY...",
//        "created_at":"...", "updated_at":"..." }], "next_cursor": null }
```
`name` is an exact-match filter over owned and shared secrets; it combines with
`after` and `limit`. `owner_agent_id` tells which agent owns each secret, so two
shared secrets with the same name can be told apart.
### Delete (owner only, permanent)
```json
{ "tool": "secret_delete", "arguments": { "secret_id": "sec_01HX..." } }
{ "tool": "secret_delete", "arguments": { "name": "db-password" } }
// → {}  (200)
```
Safe to repeat, but not idempotent in status: deleting the same secret again
changes nothing and answers `404 secret_not_found` (the same answer as an id that
never existed or is not yours).

## Validation & limits
- `name` must match `^[a-zA-Z0-9._-]{1,128}$`; else `422 invalid_argument`. A name travels in the URL query and can show up in access logs: do NOT put sensitive text in a secret's name.
- A `name` that does not match that pattern, given to `secret_get` / `secret_delete`, is a plain `404 secret_not_found`; given to `secret_list` it returns an empty page. An empty `name` on `secret_list` means no filter.
- `secret_get` / `secret_delete`: both `secret_id` and `name`, or neither (an empty string counts as not given) → `422 invalid_argument`. No key → `401` first. A malformed `secret_id` → `404 secret_not_found`.
- `value` ≤ 65,536 bytes UTF-8; base64-encode binary yourself; else `422`.
- `content_type` is an optional free-text hint (e.g. `application/json`).

## Scope rules
- Secrets are **per-(tenant, agent, name)** — your tenant comes from your API key,
  never from a tool argument; cross-tenant access is impossible by construction.
- Names are **unique per owning agent** — `secret_put` with an existing name
  overwrites and increments `version`.
- An owning agent always sees its own secrets; a recipient agent sees a shared
  secret with `access: "shared"`.

## Operator-provisioned & shared secrets (ADR-0025 D7)
Agents CANNOT grant each other access. **Sharing is operator-managed**: a tenant
operator creates an `agent_secret_grant` (admin-api) from an owner's secret to a
recipient agent. After that, the recipient can `secret_get`/`secret_list` it and
sees `access: "shared"`; only the OWNER can `secret_put` (overwrite) or
`secret_delete`. Operators can also pre-seed secrets that an agent reads at
startup — your code should `secret_list` on boot to discover what it has rather
than assume. To request a new shared secret or a pre-seeded value, ask the
operator; there is no agent-side share API.

## Safety invariants
- **Plaintext is NEVER in logs, audit payloads, OTel span attributes, or
  change-events.** The value appears ONLY in the `secret_get` response body
  (marked `x-mintkey-sensitive`). Values are envelope-encrypted (AES-256-GCM,
  fresh DEK per write, wrapped under the vault KEK) before storage.
- **Every read is audited** (`agent_secret.read` with secret_id/version/
  reader_agent_id/access — never the value). Creates/updates/deletes audit too.
- **Anti-enumeration**: `secret_get` and `secret_delete` return the SAME
  `404 secret_not_found` whether the secret doesn't exist OR exists but isn't
  visible to you — by id or by name — you cannot probe for others' secrets.
- **Deletion is permanent** — metadata row + vault blob + share grants (CASCADE)
  all gone. No soft-delete, no recovery.

## Anti-patterns
- Putting an upstream service credential/URL in `secret_put` to call it yourself → use the proxy; that credential is operator-managed.
- Calling `mintkey_request_token` before a secret tool → secrets use your API key directly; no JWT.
- Trying to share a secret agent-to-agent → ask the operator; sharing is operator-managed.
- Logging the `secret_get` value → it is sensitive; keep it in memory only.
