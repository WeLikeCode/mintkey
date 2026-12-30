# Proposal: fix 6 for agent-service-routes

## Why
Requested by CiprianSpot, 2026-12-02T19:25:40Z in FB-005 (behaviour): Read and reproduced with the same session pattern: the update path calls session.commit() inside the request session's begin() block (agent_services.py ~467) and then runs set_tenant_context (~473); SQLAlchemy 2.1 refuses a statement after that commit (InvalidRequestError: Can't operate on closed transaction inside context manager), so the route answers 500. The unit tests use a fake session whose commit() only counts.

Requested by CiprianSpot, 2026-12-02T19:25:40Z in FB-006 (behaviour): Ran with stubbed sessions: 20 concurrent unknown well-formed keys, 4 slots, 0.3 s per verify gave 0 answers 503 and 20 answers 401 in 1.57 s, so 16 waited for a slot. The capacity check (agent_principal.py ~161-165) happens before a database session is opened and two statements run, and the slot is taken later (internal.py ~94-97), so a burst passes the check and then waits.

The verifier found problems in `agent-service-routes` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-4975c7d2 (major): Feedback FB-005 (behaviour): A PATCH that changes a service's target answers 200 and stores the c...
- F-24975456 (major): Feedback FB-006 (behaviour): Requests beyond the agent routes' key-check capacity are refused at...

## Impact
The code and the tests of `agent-service-routes`.
