"""A burst beyond the agent routes' key-check capacity is refused at once.

Criterion C-69f40519: when more well-formed but unknown agent keys reach
``/v1/agent/`` at the same time than the agent routes' verify capacity, each
request that finds the capacity in use answers ``503 mintkey:auth_unavailable``
without waiting for a slot and without opening a database session; the requests
admitted within the capacity keep today's shared key-check answer, ``401`` with
``mintkey:invalid_agent_key``.

Source: openspec/changes/agent-service-routes-fix-6 — Feedback FB-006;
        Q-001 (an admitted unknown key stays ``401 mintkey:invalid_agent_key``).
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from collections.abc import AsyncIterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from httpx import ASGITransport, AsyncClient

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
ADMIN_API_SRC = os.path.join(REPO_ROOT, "apps/admin-api", "src")
MODELS_SRC = os.path.join(REPO_ROOT, "packages/python/mintkey-models")
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from admin_api.api import internal  # noqa: E402
from admin_api.auth import agent_key_guard, agent_principal  # noqa: E402
from admin_api.db.deps import get_db_session  # noqa: E402

SERVICES_PATH = "/v1/agent/services"

AUTH_UNAVAILABLE_BODY = {
    "code": "mintkey:auth_unavailable",
    "title": "Key check unavailable",
}
INVALID_AGENT_KEY_CODE = "mintkey:invalid_agent_key"


# ---------------------------------------------------------------------------
# The key is built at run time so this file holds no token-shaped value whole.
# ---------------------------------------------------------------------------


def _real_shaped_key() -> str:
    """A key with the exact shape of a real agent key: prefix + 52 chars."""
    return "mk_" + "agent_" + "A" * 52


# ---------------------------------------------------------------------------
# Fakes: one session per key check, recording that it was opened.
# ---------------------------------------------------------------------------


class _Result:
    """The slice of a SQLAlchemy result a key check reads."""

    def __init__(self, row: Any = None) -> None:
        self._row = row

    def fetchone(self) -> Any:
        return self._row


class _Session:
    """An async-context-manager session recording commits and closes."""

    def __init__(self) -> None:
        self.commits = 0
        self.closed = False

    async def __aenter__(self) -> "_Session":
        return self

    async def __aexit__(self, *exc_info: Any) -> None:
        await self.close()

    async def close(self) -> None:
        self.closed = True

    async def commit(self) -> None:
        self.commits += 1

    async def execute(
        self,
        statement: Any,
        params: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> _Result:
        return _Result()


class _SessionFactory:
    """Stand-in for ``AsyncSessionLocal`` that opens a new session per call."""

    def __init__(self) -> None:
        self.calls = 0
        self.sessions: list[_Session] = []

    def __call__(self) -> _Session:
        self.calls += 1
        session = _Session()
        self.sessions.append(session)
        return session


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


async def _capacity_size(capacity: asyncio.Semaphore) -> int:
    """Return the number of slots the agent routes' capacity has."""
    held = 0
    while not capacity.locked():
        await capacity.acquire()
        held += 1
        assert held <= 1024, "the capacity never became full"
    for _ in range(held):
        capacity.release()
    assert held > 0, "the capacity has no slot"
    return held


async def _timed_get(app: FastAPI, key: str) -> tuple[Any, float]:
    """Send one agent request and return its response and elapsed seconds."""
    started = time.monotonic()
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            SERVICES_PATH,
            headers={"Authorization": "Bearer " + key},
        )
    return response, time.monotonic() - started


def _build_app() -> FastAPI:
    """Build the real app with the env the agent route tests use."""
    os.environ.setdefault("MINTKEY_AUDIT_HMAC_KEY", "aa" * 32)
    os.environ.setdefault("MINTKEY_VAULT_BACKEND", "sqlite")

    from admin_api.main import create_app

    return create_app()


# ---------------------------------------------------------------------------
# C-69f40519 — the excess of a burst is refused at once and opens no session
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.l4("C-69f40519")
async def test_C_69f40519_burst_beyond_capacity_refuses_excess_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    key = _real_shaped_key()
    assert agent_key_guard.agent_key_shape_is_valid(key) is True

    capacity = agent_key_guard.agent_verify_capacity()
    slots = await _capacity_size(capacity)
    total = slots + max(8, slots)
    verify_delay = 0.6

    factory = _SessionFactory()
    monkeypatch.setattr(agent_principal, "AsyncSessionLocal", factory)

    async def _slow_unknown_key(session: Any, api_key: str) -> Any:
        await asyncio.sleep(verify_delay)
        return None, JSONResponse(
            status_code=401,
            content=internal.INVALID_KEY_RESPONSE,
        )

    monkeypatch.setattr(internal, "check_agent_key", _slow_unknown_key)

    app = _build_app()

    async def _route_db() -> AsyncIterator[_Session]:
        yield _Session()

    app.dependency_overrides[get_db_session] = _route_db

    results = await asyncio.wait_for(
        asyncio.gather(*[_timed_get(app, key) for _ in range(total)]),
        timeout=10.0,
    )

    refused = [(response, elapsed) for response, elapsed in results
               if response.status_code == 503]
    admitted = [(response, elapsed) for response, elapsed in results
                if response.status_code != 503]

    # More requests than capacity ran at the same time: the excess is refused.
    assert refused, "a burst beyond the capacity produced no 503"
    assert len(admitted) <= slots, (
        f"{len(admitted)} requests were admitted through {slots} slots"
    )
    assert len(admitted) + len(refused) == total

    for response, _elapsed in refused:
        assert response.status_code == 503
        assert response.json() == AUTH_UNAVAILABLE_BODY

    # A refused request never waits for a slot: it answers well before the
    # admitted request in the slot is done with its key check.
    assert max(elapsed for _response, elapsed in refused) < verify_delay * 0.75

    # An admitted unknown key keeps today's answer, not the wrong-shape one.
    for response, _elapsed in admitted:
        assert response.status_code == 401
        body = response.json()
        assert body["code"] == INVALID_AGENT_KEY_CODE
        assert "mintkey:code" not in body

    # A refused request holds no database connection: only admitted requests
    # opened the key-check session.
    assert factory.calls == len(admitted), (
        f"{factory.calls} sessions opened for {len(admitted)} admitted requests"
    )
    assert capacity.locked() is False, "the capacity was not released"
