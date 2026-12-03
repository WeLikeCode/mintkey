# Proposal: fix 1 for agent-access-requests

## Why
The verifier found problems in `agent-access-requests` that this change fixes. The findings are listed below with their ids; each task of this change names the ones it answers.

## What Changes
- F-6eb0cc43 (major): an inline suppression was not declared: tests/unit/admin_api/test_access_requests_decide.py:54 # noqa: E402, tests/unit/admin_api/test_access_requests_decide.py:55 # noqa: E402, tests/unit/admin_api/test_access_requests_decide.py:65 # noqa: E402, tests/unit/admin_api/test_access_requests_decide.py:68 # noqa: E402, tests/unit/admin_api/test_access_requests_decide.py:74 # noqa: E402. Remove each comment by fixing what it hides; declare one only if it cannot be removed

## Impact
The code and the tests of `agent-access-requests`.
