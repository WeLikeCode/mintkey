"""The PATCH that changes a service's target runs in the request transaction.

Criterion C-601d98f1 (feedback FB-005): an agent PATCHes an owned service with
a changed ``base_url`` or ``openapi_url`` through a session opened exactly as
``get_db_session`` opens it -- one transaction begun for the request.  The
answer is 200 with the updated service, and the update, the credential clear
(when ``base_url`` changed) and the audit events are stored together in that
one transaction.  The route must not commit inside the request transaction:
SQLAlchemy 2.1 refuses every statement after such a commit with
``InvalidRequestError: Can't operate on closed transaction inside context
manager``, which the route answered as a 500.

The fake session used by the other unit tests only counts ``commit()``, so it
cannot see that failure.  These tests drive the handler through a real
``AsyncSession`` backed by a real SQLite database: the transaction is
SQLAlchemy's own, begun with ``async with session.begin()`` inside the real
``get_db_session`` generator.  Only the statements that need PostgreSQL (the
tenant GUC, ``FOR UPDATE``, the audit chain and ``pg_notify``) are replaced by
test helpers that still execute on the same session, so their rows are part of
the same transaction.

Sources:
  - openspec/changes/agent-service-routes-fix-6/specs/agent-service-credential/spec.md
    -- FB-005
  - openspec/changes/agent-service-routes/specs/agent-service-routes/spec.md
    -- A publisher updates only its own services
"""

# ruff: noqa: E402 -- the service packages are imported after sys.path setup.
from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from uuid import UUID

import pytest
from fastapi import Request
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.pool import StaticPool
from sqlalchemy.util.concurrency import greenlet_spawn

REPO_ROOT = Path(__file__).resolve().parents[3]
ADMIN_API_SRC = REPO_ROOT / "apps" / "admin-api" / "src"
MODELS_SRC = REPO_ROOT / "packages" / "python" / "mintkey-models"
for _path in (ADMIN_API_SRC, MODELS_SRC):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from admin_api.api import agent_services
from admin_api.auth.agent_principal import AgentPrincipal
from admin_api.db import deps as db_deps
from admin_api.services.agent_publishing import service_view as real_service_view
from admin_api.utils.wire_ids import db_uuid_to_wire

TENANT_ID = UUID("00000000-0000-0000-0000-000000000001")
AGENT_ID = UUID("00000000-0000-0000-0000-000000000022")
SERVICE_ID = UUID("00000000-0000-0000-0000-0000000000ab")

CREATED_AT = datetime(2026, 2, 3, 4, 5, 6, tzinfo=timezone.utc)
STORED_UPDATED_AT = datetime(2026, 2, 3, 4, 5, 7, tzinfo=timezone.utc)
OLD_BASE_URL = "https://api.example.com"
NEW_BASE_URL = "https://new.example.com"
NEW_OPENAPI_URL = "https://spec.example.com/openapi.json"

# SQLite has no native datetime type; store the ISO form the handler binds.
sqlite3.register_adapter(datetime, lambda value: value.isoformat())


class _SyncEngineAdapter:
    """An AsyncEngine-shaped object whose ``sync_engine`` is a real engine.

    ``AsyncSession`` needs an async-shaped bind, but the transaction and
    statement machinery it delegates to is SQLAlchemy's ordinary ``Session``.
    The pytest environment installs no async SQLite driver, so the session
    below runs that ordinary machinery over a real SQLite engine.
    """

    def __init__(self, engine: Any) -> None:
        self.sync_engine = engine


class _RequestTransactionSession(AsyncSession):
    """A real AsyncSession that records explicit commits and rollbacks."""

    explicit_commits: int
    explicit_rollbacks: int

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.explicit_commits = 0
        self.explicit_rollbacks = 0

    async def execute(
        self,
        statement: Any,
        params: Any = None,
        **kwargs: Any,
    ) -> Any:
        """Run the statement through the proxied synchronous session."""
        return await greenlet_spawn(
            self.sync_session.execute, statement, params=params, **kwargs
        )

    async def commit(self) -> None:
        self.explicit_commits += 1
        await super().commit()

    async def rollback(self) -> None:
        self.explicit_rollbacks += 1
        await super().rollback()


def _principal() -> AgentPrincipal:
    return AgentPrincipal(tenant_id=TENANT_ID, agent_id=AGENT_ID, role="publisher")


def _service_row(
    *,
    base_url: str = OLD_BASE_URL,
    openapi_url: str | None = None,
    credential_set: bool = True,
) -> SimpleNamespace:
    """The owned row the patched lookup returns (the row and its flag)."""
    return SimpleNamespace(
        id=SERVICE_ID,
        tenant_id=TENANT_ID,
        name="My Service",
        slug="my-service",
        display_name="My Service Display",
        description="A service",
        base_url=base_url,
        auth_scheme="bearer_token",
        openapi_url=openapi_url,
        status="active",
        owner_agent_id=AGENT_ID,
        created_by_agent_id=AGENT_ID,
        credential_set=credential_set,
        created_at=CREATED_AT,
        updated_at=STORED_UPDATED_AT,
    )


def _make_engine() -> Any:
    """A real SQLite database with the columns the route reads and writes."""
    engine = create_engine("sqlite://", poolclass=StaticPool)
    with engine.begin() as conn:
        # The route deletes ``vault.credentials``; SQLite spells a schema as an
        # attached database, so the same single connection carries both.
        conn.execute(text("ATTACH DATABASE ':memory:' AS vault"))
        conn.execute(
            text(
                "CREATE TABLE services ("
                " id TEXT PRIMARY KEY, tenant_id TEXT, name TEXT, slug TEXT,"
                " display_name TEXT, description TEXT, base_url TEXT,"
                " auth_scheme TEXT, openapi_url TEXT, status TEXT,"
                " owner_agent_id TEXT, created_by_agent_id TEXT,"
                " created_at TEXT, updated_at TEXT)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE credentials ("
                " id TEXT PRIMARY KEY, tenant_id TEXT, service_id TEXT,"
                " status TEXT, auth_scheme TEXT)"
            )
        )
        conn.execute(
            text(
                "CREATE TABLE vault.credentials ("
                " id TEXT PRIMARY KEY, tenant_id TEXT, service_id TEXT,"
                " status TEXT, auth_scheme TEXT)"
            )
        )
        conn.execute(
            text("CREATE TABLE audit_events (event_type TEXT, actor_id TEXT)")
        )
        conn.execute(text("CREATE TABLE notifications (channel TEXT)"))
        conn.execute(
            text(
                "INSERT INTO services"
                " (id, tenant_id, name, slug, display_name, description,"
                "  base_url, auth_scheme, openapi_url, status,"
                "  owner_agent_id, created_by_agent_id, created_at, updated_at)"
                " VALUES"
                " (:id, :tenant_id, 'My Service', 'my-service',"
                "  'My Service Display', 'A service', :base_url,"
                "  'bearer_token', NULL, 'active', :agent_id, :agent_id,"
                "  :created_at, :updated_at)"
            ),
            {
                "id": str(SERVICE_ID),
                "tenant_id": str(TENANT_ID),
                "base_url": OLD_BASE_URL,
                "agent_id": str(AGENT_ID),
                "created_at": CREATED_AT,
                "updated_at": STORED_UPDATED_AT,
            },
        )
        conn.execute(
            text(
                "INSERT INTO credentials"
                " (id, tenant_id, service_id, status, auth_scheme)"
                " VALUES ('cred_1', :tenant_id, :service_id, 'active',"
                " 'bearer_token')"
            ),
            {"tenant_id": str(TENANT_ID), "service_id": str(SERVICE_ID)},
        )
        conn.execute(
            text(
                "INSERT INTO vault.credentials"
                " (id, tenant_id, service_id, status, auth_scheme)"
                " VALUES ('vcred_1', :tenant_id, :service_id, 'active',"
                " 'bearer_token')"
            ),
            {"tenant_id": str(TENANT_ID), "service_id": str(SERVICE_ID)},
        )
    return engine


def _sqlite_service_view(row: Any) -> dict[str, Any]:
    """The real view, with SQLite's ISO text read back as a datetime."""
    mapping = (
        dict(row._mapping) if hasattr(row, "_mapping") else vars(row).copy()
    )
    for key in ("created_at", "updated_at"):
        value = mapping.get(key)
        if isinstance(value, str):
            mapping[key] = datetime.fromisoformat(value)
    return real_service_view(SimpleNamespace(**mapping))


def _request(payload: Any) -> Request:
    raw = json.dumps(payload).encode()

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": raw, "more_body": False}

    return Request(
        {
            "type": "http",
            "method": "PATCH",
            "path": "/v1/agent/services/my-service",
            "raw_path": b"/v1/agent/services/my-service",
            "query_string": b"",
            "headers": [],
            "scheme": "http",
            "server": ("testserver", 80),
            "client": ("testclient", 123),
        },
        receive,
    )


async def _drive_in_the_request_transaction(
    monkeypatch: pytest.MonkeyPatch,
    engine: Any,
    body: dict[str, Any],
    *,
    service_row: SimpleNamespace,
) -> tuple[_RequestTransactionSession, Any, list[str]]:
    """Drive the a PATCH through the real ``get_db_session`` transaction.

    The route's session is handed out by ``AsyncSessionLocal`` exactly as
    ``get_db_session`` uses it, so the handler runs inside one transaction
    begun for the request.  Returns the session, the response and the target
    URLs the resolver was asked about.
    """
    session = _RequestTransactionSession(bind=_SyncEngineAdapter(engine))
    monkeypatch.setattr(db_deps, "AsyncSessionLocal", lambda: session)

    resolver_calls: list[str] = []

    async def _set_tenant_context(session_: Any, tenant_id: UUID) -> None:
        # A real statement on the request session: this is what SQLAlchemy
        # refuses after a commit inside the request transaction.
        await session_.execute(text("SELECT :tid"), {"tid": str(tenant_id)})

    async def _require_owned_service(
        session_: Any,
        principal: AgentPrincipal,
        service_ref: str,
        *,
        for_update: bool = False,
    ) -> SimpleNamespace:
        return service_row

    async def _audit_emit(session_: Any, **kwargs: Any) -> None:
        await session_.execute(
            text(
                "INSERT INTO audit_events (event_type, actor_id)"
                " VALUES (:event_type, :actor_id)"
            ),
            {
                "event_type": kwargs["event_type"],
                "actor_id": str(kwargs["actor_id"]),
            },
        )

    async def _notify_change(
        session_: Any, channel: str, payload: dict[str, Any]
    ) -> None:
        await session_.execute(
            text("INSERT INTO notifications (channel) VALUES (:channel)"),
            {"channel": channel},
        )

    async def _check_target(url: str) -> None:
        resolver_calls.append(url)

    monkeypatch.setattr(agent_services, "set_tenant_context", _set_tenant_context)
    monkeypatch.setattr(
        agent_services, "require_owned_service", _require_owned_service
    )
    monkeypatch.setattr(agent_services, "audit_emit", _audit_emit)
    monkeypatch.setattr(agent_services, "notify_change", _notify_change)
    monkeypatch.setattr(agent_services, "check_agent_target_url", _check_target)
    monkeypatch.setattr(agent_services, "service_view", _sqlite_service_view)

    dependency = db_deps.get_db_session()
    assert await anext(dependency) is session

    error: Exception | None = None
    try:
        try:
            response = await agent_services._update_agent_service(
                service_ref="my-service",
                request=_request(body),
                principal=_principal(),
                session=session,
            )
        except Exception as exc:  # asserted below, never swallowed
            error = exc

        assert error is None, (
            "the PATCH raised inside the request transaction instead of "
            f"answering 200: {type(error).__name__}: {error}"
        )
        assert session.explicit_commits == 0, (
            "the route committed inside the request transaction opened by "
            "get_db_session; SQLAlchemy then refuses the next statement"
        )
        assert response.status_code == 200, response.body
        return session, response, resolver_calls
    finally:
        # Run the dependency's exit code (begin's COMMIT, then close).  When
        # the handler already failed, keep that failure instead of replacing
        # it with the transaction teardown error.
        try:
            await anext(dependency)
        except StopAsyncIteration:
            pass
        except Exception:
            if error is None:
                raise


def _answer(response: Any) -> dict[str, Any]:
    return json.loads(response.body)


def _committed_events(engine: Any) -> list[str]:
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT event_type FROM audit_events")).fetchall()
    return [row[0] for row in rows]


# ---------------------------------------------------------------------------
# C-601d98f1 — a changed base_url is stored with its clear and audit events
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-601d98f1")
@pytest.mark.asyncio
async def test_C_601d98f1_changed_base_url_commits_update_clear_and_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = _make_engine()
    service_row = _service_row()

    _session, response, resolver_calls = await _drive_in_the_request_transaction(
        monkeypatch,
        engine,
        {"base_url": NEW_BASE_URL},
        service_row=service_row,
    )

    body = _answer(response)
    assert body["id"] == db_uuid_to_wire(SERVICE_ID, "svc")
    assert body["base_url"] == NEW_BASE_URL
    assert body["credential_cleared"] is True
    assert body["credential_set"] is False
    assert body["updated_at"] is not None
    assert resolver_calls == [NEW_BASE_URL]

    # The dependency committed once, after the handler returned: the update,
    # both credential deletes and the audit rows are visible together.
    with engine.connect() as conn:
        stored = conn.execute(text("SELECT base_url FROM services")).scalar_one()
        assert stored == NEW_BASE_URL
        assert conn.execute(
            text("SELECT count(*) FROM credentials")
        ).scalar_one() == 0
        assert conn.execute(
            text("SELECT count(*) FROM vault.credentials")
        ).scalar_one() == 0
        channels = [
            row[0]
            for row in conn.execute(
                text("SELECT channel FROM notifications")
            ).fetchall()
        ]
        assert channels == ["mintkey:service"]

    events = _committed_events(engine)
    assert "service.updated" in events
    assert "service.credential.cleared" in events


# ---------------------------------------------------------------------------
# C-601d98f1 — a changed openapi_url is stored in the same transaction
# ---------------------------------------------------------------------------


@pytest.mark.l4("C-601d98f1")
@pytest.mark.asyncio
async def test_C_601d98f1_changed_openapi_url_commits_the_update_and_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = _make_engine()
    service_row = _service_row()

    _session, response, resolver_calls = await _drive_in_the_request_transaction(
        monkeypatch,
        engine,
        {"openapi_url": NEW_OPENAPI_URL},
        service_row=service_row,
    )

    body = _answer(response)
    assert body["openapi_url"] == NEW_OPENAPI_URL
    assert body["credential_cleared"] is False
    assert body["credential_set"] is True
    assert resolver_calls == [NEW_OPENAPI_URL]

    with engine.connect() as conn:
        stored = conn.execute(
            text("SELECT openapi_url FROM services")
        ).scalar_one()
        assert stored == NEW_OPENAPI_URL
        assert conn.execute(
            text("SELECT count(*) FROM credentials")
        ).scalar_one() == 1
        assert conn.execute(
            text("SELECT count(*) FROM vault.credentials")
        ).scalar_one() == 1

    events = _committed_events(engine)
    assert "service.updated" in events
    assert "service.credential.cleared" not in events
