# Issue Intake — 2026-12-07-agent-secret-lookup

Source: GitHub issue #491 (WeLikeCode/mintkey), "DX gaps found integrating Mintkey as a secret-store backend (agent tools API)". Decisions: [ADR-0035](../../../docs/architecture/01-architecture/adr/0035-agent-secret-lookup-by-name.md); spec `openspec/specs/agent-secret-storage/spec.md`.

## Problem statement
The agent secret tools are keyed unevenly and described inaccurately. `secret_put` takes a `name`, but `secret_get`/`secret_delete` take only the `sec_` id and `secret_list` has no filter. `secret_delete` is documented as idempotent but answers 404 the second time. The REST form of the tools is in no REST contract, the tools base URL is not documented, and `secret_put` answers 200 for create and overwrite without saying so.

## User-visible symptom
A client that stored `openrouter.key` must page `secret_list` and match names to read or delete it. A client that trusts the contract and re-deletes sees a 404 it was told would not happen. Two shared secrets of the same name look the same in the list.

## Expected behavior
`secret_get` and `secret_delete` take exactly one of `secret_id` or `name` (the caller's own secrets only); `secret_list` takes an exact-match `name`; list items carry `owner_agent_id`; every text says that a second delete answers `secret_not_found`; an agent-facing OpenAPI document describes the four REST paths; the base URL (`mcp_url`, `MINTKEY_MCP_URL`) and the 200-on-create of `secret_put` are documented.

## Evidence
- `apps/mcp-server/src/mcp_server/tools/secret_get.py`, `secret_delete.py`: `secret_id: str = Query(...)`, no `name`.
- `apps/mcp-server/src/mcp_server/tools/secret_delete.py`: ownership lookup returns 404 before the delete; docstring says "Idempotent: returns success even if the row was already absent".
- `apps/mcp-server/tests/test_secret_tools.py::test_secret_delete_idempotent`: the second call is asserted to be 404.
- `docs/architecture/contracts/rest/openapi.yaml`: no `/v1/tools/secret_*` paths.
- Issue #491 items 1-5, 7, 8.

## Scope
`apps/mcp-server` secret tools, JSON-RPC schemas and descriptions; `tools.yaml`; new `agent-tools.openapi.yaml` and its validation in CI and the Makefile; ADR-0035 and the `agent-secret-storage` spec; agent guides, HOW-TO, ENDPOINT_COVERAGE; `scripts/e2e_smoke.py` step_agent_secrets; proposal P-012 and one open question (no code for item 6).

## Out of scope
Any Liquibase change; `secret_put` behaviour; admin-api and its `openapi.yaml`; audit events and payloads; the operator listing; any other tool; docker-compose `DATABASE_URL` lines; `perm_id` in the grant audit event; the audit-chain check; a short-lived token for the agent tools (proposal only).

## Risk level
security (a lookup by name in the tenant-isolated secret store: it must never reach another agent's secret), docs, other (contract).

## Verification target
`apps/mcp-server` full test suite, `ruff check apps/mcp-server/src`, `tests/acceptance/test_openapi_parity.py`, `tests/acceptance/test_no_plaintext_in_secret_audit.py`, the contract validators (OpenAPI x2, JSON Schemas, MCP tools YAML), `openspec validate agent-secret-storage --type spec --strict`. The e2e smoke step covers the same cases against a live stack (not run here).

## Owner decisions needed
None open: decided 2026-12-07 by the owner's delegate (lookup by name among own secrets only; delete stays 404; name filter on the list; `owner_agent_id` on list items; token as a proposal only).
