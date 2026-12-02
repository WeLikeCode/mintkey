# Proposal: fix 7 for agent-service-routes

## Why
The verifier found problems in `agent-service-routes` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-6eb0cc43 (major): an inline suppression was not declared: tests/unit/admin_api/test_agent_key_capacity_burst.py:35 # noqa: E402, tests/unit/admin_api/test_agent_key_capacity_burst.py:36 # noqa: E402, tests/unit/admin_api/test_agent_key_capacity_burst.py:37 # noqa: E402. Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Impact
The code and the tests of `agent-service-routes`.
