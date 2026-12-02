# Spec Delta

## Purpose
A publisher agent writes the credential of a service it owns and never reads it back. The credential is bound to the service's target and stored so that the proxy connects only to public addresses. The audit contract lists the events these routes write.

## ADDED Requirements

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
