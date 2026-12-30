# agent-service-credential Specification

## Purpose
A publisher agent writes the credential of a service it owns and never reads it back. The credential is bound to the
service's target and stored so that the proxy connects only to public addresses. The audit contract lists the events these
routes write.

## Requirements

### Requirement: A credential is written, never read, and bound to its target
`PUT /v1/agent/services/{service_ref}/credential` SHALL read its JSON body itself, not through request-model validation, so
that no refusal echoes the input (the value is a secret): it SHALL answer the 422 of "Every error of the service routes has one
body" (`{"code": "mintkey:validation_failed", "title": "Invalid request body", "field": <name or null>}`) for a body that is
not a JSON object, has a key other than `value`, `header_name` and `query_param` (`field` null), or has a bad field. It accepts `{value, header_name?, query_param?}`, `value` 1 to 8192 characters without CR, LF or NUL, for an owned
service only, resolved through `require_owned_service(..., for_update=True)`. A service whose `auth_scheme` is not one of
`bearer_token`, `api_key_header`, `api_key_query`, `basic_auth` SHALL answer that 422 with `field`
`auth_scheme`. `api_key_header` needs `header_name` (`^[A-Za-z0-9-]{1,64}$`, not `host`, `content-length`,
`transfer-encoding`, `connection` or `x-mintkey-*`, any case), `api_key_query` needs `query_param`
(`^[A-Za-z0-9_.-]{1,64}$`), the other schemes take neither. The route SHALL call `VaultAdapterClient.put_credential` once
with the service's `auth_scheme`, `base_url` as `target_url` and `egress_scope="public"` (the parameter of
`proxy-public-egress`); in the request's transaction supersede the active `credentials` rows of the service, insert the new
metadata row and set `services.current_key_version` and `updated_at` (one `now` value, returned as `updated_at`, no re-read); write
`service.credential.set`; send the `mintkey:credential` NOTIFY of step 6 of `create_credential` (`credential.registered` for key
version 1, else `credential.rotated`; `tenant_id`, `service_id` and the `cred_` id, no value); and answer 200 with exactly `{service_id, credential_set: true, updated_at}`; the tenant context is set first. Neither the response, an audit payload, nor any statement parameter SHALL
contain the value, a hash, a prefix, a length or a fingerprint of it. A vault failure SHALL answer the 502
`mintkey:vault_unavailable` of that requirement before any metadata statement or event.

#### Scenario: a bearer credential
- **WHEN** a publisher puts the value `s3cret-value-123` on an owned `bearer_token` service
- **THEN** `put_credential` was called once with that value as `plaintext`, the base URL as `target_url` and `egress_scope`
  `public`, and no statement names `egress_scope`; the answer has exactly the three keys, with the `updated_at` bound in the `services` UPDATE; one `mintkey:credential` NOTIFY `credential.registered` was sent; and the text of the
  response, of the NOTIFY, of every `audit_emit` call and of every statement and its parameters does not contain `s3cret-value-123`

#### Scenario: header and query names
- **WHEN** an `api_key_header` service gets no `header_name`, `Host`, `X-Mintkey-Test`, then `X-Api-Key`; a `bearer_token`
  service gets a `header_name`; an `api_key_query` service gets no `query_param`
- **THEN** all but the fourth answer 422 `mintkey:validation_failed`; the fourth answers 200 with `X-Api-Key` passed to
  `put_credential`

#### Scenario: bad values, other owners, a failing vault, an unsupported scheme
- **WHEN** the value is empty, 8193 characters long or `s3cret-value-123` plus a line feed; the service belongs to another
  agent; `put_credential` raises; or the service's scheme is `ssh_private_key`
- **THEN** the answers have the bodies of that requirement and "Every error of the service routes has one body": 422 `mintkey:validation_failed` three times (no body contains `s3cret-value-123`), 403
  `mintkey:not_owner`, 502 `mintkey:vault_unavailable` and 422 `mintkey:validation_failed` with `field` `auth_scheme`; no
  metadata statement and no event ran, and `put_credential` was not called for the last

#### Scenario: the row is locked before the vault write
- **WHEN** a publisher writes a credential on an owned service
- **THEN** the first statement that names `services` after the tenant context contains `FOR UPDATE`, `put_credential` was
  called after it, and every metadata statement and `audit_emit` call came after `put_credential`

### Requirement: The new events are in the audit contract
`audit-event.schema.json` SHALL define `ev_service_credential_set` (payload `{service_id, key_version, auth_scheme}`) and
`ev_service_credential_cleared` (`{service_id, reason, fields_changed}`), all keys required, `additionalProperties` false,
none holding a credential, each in `oneOf` and `discriminator.mapping`. It SHALL add `owner_agent_id` to the payload
properties of `ev_service_registered` without adding it to `required`, and add `auth_scheme` to the `fields_changed` enum of
`ev_service_updated`, which keeps its six values.

#### Scenario: the contract lists them
- **WHEN** the schema is loaded as JSON
- **THEN** the two definitions, their mapping and `oneOf` entries exist with those keys; `owner_agent_id` is a property of
  `ev_service_registered` and is not in its `required` list; the `fields_changed` enum is `display_name`, `description`,
  `base_url`, `actions`, `openapi_url`, `status`, `auth_scheme`

### Requirement: Unknown agent keys on the agent routes cannot slow the MCP server's key checks — feedback FB-001
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: Unknown agent keys on the agent routes cannot slow the MCP server's key checks
- **WHEN** requests to /v1/agent/ carry well-formed but unknown agent keys faster than they can be verified, or carry a bearer that is not mk_agent_ followed by the exact length and alphabet of a real key
- **THEN** /v1/internal/validate-agent-key is not delayed by them: the agent routes verify keys with a bounded capacity of their own, a request that finds that capacity full answers 503 mintkey:auth_unavailable at once instead of waiting, and a bearer of the wrong shape answers 401 mintkey:auth_required wit...

### Requirement: The target check of an agent-supplied URL is bounded in time and holds no database connection — feedback FB-002
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: The target check of an agent-supplied URL is bounded in time and holds no database connection
- **WHEN** an agent creates or updates a service whose base_url or openapi_url names a host that resolves slowly or not at all
- **THEN** the check finishes within a bounded time and answers mintkey:target_not_allowed (unresolvable) when it runs out, and the request holds no database connection or transaction while it waits for the resolver

### Requirement: service.credential.set matches its schema — feedback FB-003
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: service.credential.set matches its schema
- **WHEN** an agent sets the credential of a service it owns
- **THEN** the service.credential.set audit event has target_type service and target_id the service's id, and the emitted event validates against its definition in audit-event.schema.json

### Requirement: Invalid field values answer 422, never 500 or a silent 200 — feedback FB-004
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: Invalid field values answer 422, never 500 or a silent 200
- **WHEN** an agent creates or updates a service with a display_name, description, base_url or openapi_url longer than the stored column allows, an empty display_name, or a PATCH that sets a field to null
- **THEN** the answer is 422 with the agent error body naming the field, the service is unchanged, and no answer is a 500 or a 200 that changed nothing

### Requirement: A PATCH that changes a service's target answers 200 and stores the change — feedback FB-005
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: A PATCH that changes a service's target answers 200 and stores the change
- **WHEN** an agent PATCHes a service it owns with a changed base_url or openapi_url, with the route's request session opened as get_db_session opens it (one transaction begun for the request)
- **THEN** the answer is 200 with the updated service, and the update, the clear of a stored credential when the target changed, and the audit events are stored together in one transaction; a test drives this path through a real AsyncSession that begins its transaction the way get_db_session does, not only...

### Requirement: Requests beyond the agent routes' key-check capacity are refused at once — feedback FB-006
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: Requests beyond the agent routes' key-check capacity are refused at once
- **WHEN** more requests with well-formed but unknown agent keys reach /v1/agent/ at the same time than the agent routes' verification capacity
- **THEN** each request that finds the capacity in use answers 503 mintkey:auth_unavailable without waiting for a slot, and holds no database connection while it is refused; requests within the capacity answer 401 mintkey:auth_required as now
