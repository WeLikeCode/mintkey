# Proposal: fix 1 for agent-granted-access

## Why
The verifier found problems in `agent-granted-access` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-6eb0cc43 (major): an inline suppression was not declared: tests/unit/admin_api/test_agent_grants_service.py:41 # noqa: E402, tests/unit/admin_api/test_agent_grants_service.py:42 # noqa: E402, tests/unit/admin_api/test_agent_grants_service.py:47 # noqa: E402, tests/unit/admin_api/test_agent_grants_service.py:48 # noqa: E402. Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Impact
The code and the tests of `agent-granted-access`.
