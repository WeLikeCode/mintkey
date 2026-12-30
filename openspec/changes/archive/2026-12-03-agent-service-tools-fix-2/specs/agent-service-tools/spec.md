# Spec Delta

## Purpose
Four MCP tools let a publisher agent create, update and list its own services and write a service credential, by forwarding its own key to the routes of `agent-service-routes`.

## ADDED Requirements

### Requirement: A refused publisher tool call is recorded in the caller's audit chain — feedback FB-001
The behaviour pinned by the scenarios below SHALL hold.

#### Scenario: A refused publisher tool call is recorded in the caller's audit chain
- **WHEN** an agent whose role is not publisher calls one of the publisher tools (MCP tools/call or REST /v1/tools/*)
- **THEN** the answer is the 403 / JSON-RPC refusal as now, and exactly one agent.operation.denied event is stored in the caller's tenant audit chain, written with the caller's tenant as the session's tenant context like the other audited MCP tools, with actor and target the agent and its wire id, and the e...
