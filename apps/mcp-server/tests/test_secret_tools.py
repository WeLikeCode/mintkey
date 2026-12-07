"""
Unit tests for MCP agent secret tools (ADR-0025).

Tests secret_put, secret_get, secret_list, secret_delete — each with mocked
DB, vault gRPC client, and agent context.

Follows the test_email_tools.py pattern: asyncio.run, create_app,
dependency_overrides on get_agent_context + get_db_session, mock vault client.

Key invariants asserted:
  - Anti-enumeration: non-owned == nonexistent response (EQUALITY check).
  - Oversized value rejected (>65536 bytes).
  - Unauthenticated calls return 401.
  - owner/shared distinction in list and get responses.
  - Delete is safe to repeat: the second call is 404 secret_not_found.
  - Audit payload contains no plaintext value.
  - Lookup by name (ADR-0035): exactly one of secret_id / name, own secrets only.
  - secret_list name filter and owner_agent_id (ADR-0035).

Source: ADR-0025, ADR-0035; spec agent-secret-storage; design.md D3, D6, D9.
"""
from __future__ import annotations

import asyncio
import re
import uuid
from contextlib import contextmanager
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient, ASGITransport

from mcp_server.utils.wire_ids import db_uuid_to_wire

# ---------------------------------------------------------------------------
# Test constants
# ---------------------------------------------------------------------------

_AGENT_A_ID = str(uuid.uuid4())
_AGENT_B_ID = str(uuid.uuid4())
_TENANT_ID = str(uuid.uuid4())

# A known sec_ wire ID for a "real" secret owned by agent A
_SECRET_UUID = str(uuid.uuid4())
# Build wire form: since we can't run db_uuid_to_wire in test setup easily,
# we use a canonical wire ID format from a fixed UUID.
# We'll mock the DB to return rows with .id = _SECRET_UUID.
_SECRET_WIRE = "sec_AAAAAAAAAAAAAAAAAAAAAAAAA1"  # placeholder — we'll decode in tests

_GRANT_AGENT_UUID = str(uuid.uuid4())

_PLAINTEXT = b"sup3rs3cr3t"


@pytest.fixture(autouse=True)
def _fake_agent_key_validation(monkeypatch):
    """
    Judge every mk_agent_ key valid in-process, as test_rest_auth_unavailable
    does. Without this the middleware asks admin-api and answers 503
    auth_unavailable when it is unreachable, which depends on test order.
    """
    import mcp_server.main as _main_mod
    import mcp_server.tools.jsonrpc as _jsonrpc_mod

    async def _validate(key):
        return {"agent_id": _AGENT_A_ID, "tenant_id": _TENANT_ID}, None

    monkeypatch.setattr(_main_mod, "validate_agent_key", _validate)
    monkeypatch.setattr(_jsonrpc_mod, "validate_agent_key", _validate)


# ---------------------------------------------------------------------------
# Helpers — fake DB session
# ---------------------------------------------------------------------------

def _make_row(**kwargs):
    """Create a MagicMock that has dot-attribute access for columns."""
    row = MagicMock()
    for k, v in kwargs.items():
        setattr(row, k, v)
    return row


# ---------------------------------------------------------------------------
# App builder
# ---------------------------------------------------------------------------

def _build_secret_app(
    *,
    agent_id: str = _AGENT_A_ID,
    secret_exists: bool = True,
    secret_owned_by_caller: bool = True,
    grant_exists: bool = False,
    existing_version: int | None = None,
    list_rows: list | None = None,
    vault_plaintext: bytes | None = _PLAINTEXT,
    store: list | None = None,
):
    """
    Build a FastAPI app with mocked agent context + DB session for secret tools.

    DB mock rules:
      - params with "stid" + "sagent" + "sname" → owner lookup for secret_put
      - params with "cagent"/"dagent" + "gsecret"/"dsecret" → visibility/ownership for get/delete
      - params with "lagent" → list query
      - params with "gname" / "dname" → by-name lookup for get / delete; answered
        from `store` (dicts with id, agent_id, name, version, content_type):
        a row is found only when its agent_id equals the BOUND caller id and its
        name equals the BOUND name
      - all other queries (set_tenant_context) → empty result

    Every statement is logged on app.state.sql_log as (sql text, params).
    """
    import mcp_server.main as _main_mod
    from mcp_server.db.session import get_db_session
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()
    app.state.sql_log = []

    async def _fake_agent_context():
        return {"agent_id": agent_id, "tenant_id": _TENANT_ID}

    app.dependency_overrides[get_agent_context] = _fake_agent_context

    def _by_name(bound_agent, bound_name):
        for r in store or []:
            if r["agent_id"] == bound_agent and r["name"] == bound_name:
                return r
        return None

    async def _fake_db_session() -> AsyncGenerator:
        session = AsyncMock()
        audit_calls: list = []

        async def _execute(stmt, params=None, **kw):
            result = MagicMock()
            result.fetchone = MagicMock(return_value=None)
            result.fetchall = MagicMock(return_value=[])
            p = params or {}

            stmt_str = str(stmt)
            app.state.sql_log.append((stmt_str, dict(p)))

            # secret_get by name — binds gnagent + gname
            if "gname" in p:
                r = _by_name(p.get("gnagent"), p["gname"])
                if r is not None:
                    result.fetchone.return_value = _make_row(
                        id=r["id"], name=r["name"], version=r["version"],
                        content_type=r["content_type"], access="owner",
                    )

            # secret_delete by name — binds dnagent + dname
            elif "dname" in p:
                r = _by_name(p.get("dnagent"), p["dname"])
                if r is not None:
                    result.fetchone.return_value = _make_row(id=r["id"], name=r["name"])

            # secret_put: check existing row — has stid + sagent + sname
            elif "stid" in p and "sagent" in p and "sname" in p:
                if existing_version is not None and secret_exists:
                    row = _make_row(id=_SECRET_UUID, version=existing_version)
                    result.fetchone.return_value = row
                else:
                    result.fetchone.return_value = None

            # secret_get: visibility query — has cagent + gsecret + gtid
            elif "cagent" in p and "gsecret" in p:
                if secret_exists:
                    if secret_owned_by_caller:
                        row = _make_row(
                            id=_SECRET_UUID,
                            name="db-password",
                            version=1,
                            content_type="text/plain",
                            access="owner",
                        )
                        result.fetchone.return_value = row
                    elif grant_exists:
                        row = _make_row(
                            id=_SECRET_UUID,
                            name="db-password",
                            version=1,
                            content_type=None,
                            access="shared",
                        )
                        result.fetchone.return_value = row
                    else:
                        result.fetchone.return_value = None
                else:
                    result.fetchone.return_value = None

            # secret_delete: ownership check — has dsecret + dtid + dagent
            elif "dsecret" in p and "dagent" in p:
                if secret_exists and secret_owned_by_caller:
                    row = _make_row(id=_SECRET_UUID, name="db-password")
                    result.fetchone.return_value = row
                else:
                    result.fetchone.return_value = None

            # secret_list: union query — has lagent + ltid
            elif "lagent" in p:
                rows = list_rows if list_rows is not None else []
                result.fetchall = MagicMock(return_value=rows)

            # audit_emit: pg_advisory_xact_lock and chain head queries
            elif "lock_id" in p:
                result.fetchone.return_value = None
            elif "tid" in p and "FOR UPDATE" in stmt_str:
                result.fetchone.return_value = None

            return result

        session.execute = _execute
        session.commit = AsyncMock()
        yield session

    app.dependency_overrides[get_db_session] = _fake_db_session
    return app


def _run(coro):
    """Run an async coroutine in a new event loop (test helper)."""
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# Vault client mock helper
# ---------------------------------------------------------------------------

def _mock_vault_put():
    """Patch vault put to return success."""
    return patch(
        "mcp_server.tools.secret_put.get_agent_secrets_vault_client",
        new=AsyncMock(return_value=AsyncMock(
            put_agent_secret=AsyncMock(return_value={"kek_version": 1}),
        )),
    )


def _mock_vault_get(plaintext: bytes | None = _PLAINTEXT):
    """Patch vault get to return plaintext (or None)."""
    return patch(
        "mcp_server.tools.secret_get.get_agent_secrets_vault_client",
        new=AsyncMock(return_value=AsyncMock(
            get_agent_secret=AsyncMock(return_value=plaintext),
        )),
    )


def _mock_vault_delete():
    """Patch vault delete to return True."""
    return patch(
        "mcp_server.tools.secret_delete.get_agent_secrets_vault_client",
        new=AsyncMock(return_value=AsyncMock(
            delete_agent_secret=AsyncMock(return_value=True),
        )),
    )


@contextmanager
def _vault(plaintext: bytes | None = _PLAINTEXT):
    """Patch the vault client of get and delete; yield (get_mock, delete_mock)."""
    get_mock = AsyncMock(return_value=plaintext)
    delete_mock = AsyncMock(return_value=True)
    client = AsyncMock(get_agent_secret=get_mock, delete_agent_secret=delete_mock)
    with patch(
        "mcp_server.tools.secret_get.get_agent_secrets_vault_client",
        new=AsyncMock(return_value=client),
    ), patch(
        "mcp_server.tools.secret_delete.get_agent_secrets_vault_client",
        new=AsyncMock(return_value=client),
    ):
        yield get_mock, delete_mock


def _secret(agent_id: str, name: str = "db-password", **kw) -> dict:
    """A stored secret for the by-name fake store."""
    return {
        "id": kw.get("id", str(uuid.uuid4())),
        "agent_id": agent_id,
        "name": name,
        "version": kw.get("version", 1),
        "content_type": kw.get("content_type", "text/plain"),
    }


def _call(app, method: str, path: str, **kw):
    """One authenticated request through the ASGI app."""
    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(
                method, path,
                headers={"Authorization": "Bearer mk_agent_test"}, **kw,
            )
    return _run(_inner())


def _build_unauth_app():
    """App whose agent context is None (no valid key)."""
    import mcp_server.main as _main_mod
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()

    async def _no_ctx():
        return None

    app.dependency_overrides[get_agent_context] = _no_ctx
    return app


# ---------------------------------------------------------------------------
# secret_put tests
# ---------------------------------------------------------------------------

def test_secret_put_create_returns_200_version_1():
    """secret_put creates a new secret (first store, version=1)."""
    app = _build_secret_app(secret_exists=False)
    with _mock_vault_put():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post(
                    "/v1/tools/secret_put",
                    json={"name": "db-password", "value": "s3cr3t"},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["name"] == "db-password"
    assert data["version"] == 1
    assert data["secret_id"].startswith("sec_")


def test_secret_put_overwrite_increments_version():
    """secret_put on existing name increments version."""
    app = _build_secret_app(secret_exists=True, existing_version=3)
    with _mock_vault_put():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post(
                    "/v1/tools/secret_put",
                    json={"name": "db-password", "value": "new-value"},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 200, resp.text
    assert resp.json()["version"] == 4


def test_secret_put_oversized_value_rejected():
    """secret_put rejects value > 65536 bytes."""
    app = _build_secret_app()
    big_value = "x" * 65537
    with _mock_vault_put():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post(
                    "/v1/tools/secret_put",
                    json={"name": "big", "value": big_value},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 422
    assert "invalid_argument" in resp.json()["code"]


@pytest.mark.parametrize("bad_name", ["bad name with spaces!", "trailing-newline\n"])
def test_secret_put_invalid_name_rejected(bad_name):
    """secret_put rejects names with invalid characters (the same rule as lookup by name)."""
    app = _build_secret_app()
    with _mock_vault_put():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.post(
                    "/v1/tools/secret_put",
                    json={"name": bad_name, "value": "x"},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 422


def test_secret_put_unauthenticated_returns_401():
    """secret_put returns 401 when agent_ctx is None."""
    import mcp_server.main as _main_mod
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()

    async def _no_ctx():
        return None

    app.dependency_overrides[get_agent_context] = _no_ctx

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post(
                "/v1/tools/secret_put",
                json={"name": "x", "value": "y"},
            )

    resp = _run(_inner())
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# secret_get tests
# ---------------------------------------------------------------------------

def test_secret_get_owner_success():
    """secret_get returns plaintext for the owning agent."""
    app = _build_secret_app(secret_owned_by_caller=True)
    with _mock_vault_get(_PLAINTEXT):
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.get(
                    "/v1/tools/secret_get",
                    params={"secret_id": "sec_" + "A" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["value"] == _PLAINTEXT.decode()
    assert data["access"] == "owner"
    assert data["name"] == "db-password"
    assert data["version"] == 1


def test_secret_get_shared_returns_access_shared():
    """secret_get returns access=shared for a grant holder."""
    app = _build_secret_app(
        agent_id=_AGENT_B_ID,
        secret_owned_by_caller=False,
        grant_exists=True,
    )
    with _mock_vault_get(_PLAINTEXT):
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.get(
                    "/v1/tools/secret_get",
                    params={"secret_id": "sec_" + "A" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 200, resp.text
    assert resp.json()["access"] == "shared"


def test_secret_get_nonexistent_returns_404_secret_not_found():
    """secret_get returns 404 secret_not_found for a nonexistent secret."""
    app = _build_secret_app(secret_exists=False)
    with _mock_vault_get(None):
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.get(
                    "/v1/tools/secret_get",
                    params={"secret_id": "sec_" + "B" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 404
    assert resp.json()["code"] == "mintkey:secret_not_found"


def test_secret_get_anti_enumeration_not_owned_equals_nonexistent():
    """
    Anti-enumeration: not-owned secret and nonexistent secret return
    IDENTICAL status code and code field.
    """
    # Case A: secret exists but agent is not owner and has no grant
    app_not_owned = _build_secret_app(
        agent_id=_AGENT_B_ID,
        secret_exists=True,
        secret_owned_by_caller=False,
        grant_exists=False,
    )
    # Case B: secret genuinely does not exist
    app_missing = _build_secret_app(secret_exists=False)

    async def _get(app):
        with patch(
            "mcp_server.tools.secret_get.get_agent_secrets_vault_client",
            new=AsyncMock(return_value=AsyncMock(
                get_agent_secret=AsyncMock(return_value=None),
            )),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.get(
                    "/v1/tools/secret_get",
                    params={"secret_id": "sec_" + "C" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )

    resp_not_owned = _run(_get(app_not_owned))
    resp_missing = _run(_get(app_missing))

    # EQUALITY assertion — status and code must be identical
    assert resp_not_owned.status_code == resp_missing.status_code, (
        f"Status mismatch: not_owned={resp_not_owned.status_code} "
        f"vs missing={resp_missing.status_code}"
    )
    assert resp_not_owned.json()["code"] == resp_missing.json()["code"], (
        f"Code mismatch: not_owned={resp_not_owned.json()} "
        f"vs missing={resp_missing.json()}"
    )


def test_secret_get_unauthenticated_returns_401():
    """secret_get returns 401 when agent_ctx is None."""
    import mcp_server.main as _main_mod
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()

    async def _no_ctx():
        return None

    app.dependency_overrides[get_agent_context] = _no_ctx

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(
                "/v1/tools/secret_get",
                params={"secret_id": "sec_" + "A" * 26},
            )

    resp = _run(_inner())
    assert resp.status_code == 401


def test_secret_get_audit_payload_contains_no_value():
    """
    Audit payload from secret_get must not contain the plaintext value.
    We capture the audit_emit call and inspect its payload argument.
    """
    app = _build_secret_app(secret_owned_by_caller=True)
    captured_payloads: list = []

    original_emit = None

    async def _capturing_audit_emit(**kwargs):
        captured_payloads.append(kwargs.get("payload", {}))

    with _mock_vault_get(_PLAINTEXT):
        with patch("mcp_server.tools.secret_get.audit_emit", side_effect=_capturing_audit_emit):
            async def _inner():
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.get(
                        "/v1/tools/secret_get",
                        params={"secret_id": "sec_" + "A" * 26},
                        headers={"Authorization": "Bearer mk_agent_test"},
                    )
            resp = _run(_inner())

    assert resp.status_code == 200
    # Every audit payload emitted must NOT contain the plaintext value
    for p in captured_payloads:
        payload_str = str(p)
        assert _PLAINTEXT.decode() not in payload_str, (
            f"Plaintext leaked into audit payload: {payload_str}"
        )
        assert "value" not in p, f"Audit payload has 'value' key: {p}"


# ---------------------------------------------------------------------------
# secret_list tests
# ---------------------------------------------------------------------------

def test_secret_list_returns_owned_and_shared():
    """secret_list returns owned + shared secrets with correct access markers."""
    import datetime

    owned_row = _make_row(
        id=str(uuid.uuid4()),
        name="owned-secret",
        version=2,
        size_bytes=10,
        content_type="text/plain",
        access="owner",
        owner_agent_id=_AGENT_A_ID,
        created_at=datetime.datetime(2026, 1, 1),
        updated_at=datetime.datetime(2026, 1, 2),
    )
    shared_row = _make_row(
        id=str(uuid.uuid4()),
        name="shared-secret",
        version=1,
        size_bytes=5,
        content_type=None,
        access="shared",
        owner_agent_id=_AGENT_B_ID,
        created_at=datetime.datetime(2026, 1, 3),
        updated_at=datetime.datetime(2026, 1, 3),
    )

    app = _build_secret_app(list_rows=[owned_row, shared_row])

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(
                "/v1/tools/secret_list",
                headers={"Authorization": "Bearer mk_agent_test"},
            )

    resp = _run(_inner())
    assert resp.status_code == 200, resp.text
    data = resp.json()
    secrets = data["secrets"]
    assert len(secrets) == 2
    accesses = {s["access"] for s in secrets}
    assert "owner" in accesses
    assert "shared" in accesses
    # No values in list response
    for s in secrets:
        assert "value" not in s


def test_secret_list_no_values_in_response():
    """secret_list never includes value field."""
    import datetime

    row = _make_row(
        id=str(uuid.uuid4()),
        name="my-secret",
        version=1,
        size_bytes=7,
        content_type=None,
        access="owner",
        owner_agent_id=_AGENT_A_ID,
        created_at=datetime.datetime(2026, 1, 1),
        updated_at=datetime.datetime(2026, 1, 1),
    )
    app = _build_secret_app(list_rows=[row])

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(
                "/v1/tools/secret_list",
                headers={"Authorization": "Bearer mk_agent_test"},
            )

    resp = _run(_inner())
    assert resp.status_code == 200
    for secret in resp.json()["secrets"]:
        assert "value" not in secret


def test_secret_list_unauthenticated_returns_401():
    """secret_list returns 401 when agent_ctx is None."""
    import mcp_server.main as _main_mod
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()

    async def _no_ctx():
        return None

    app.dependency_overrides[get_agent_context] = _no_ctx

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get("/v1/tools/secret_list")

    resp = _run(_inner())
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# secret_delete tests
# ---------------------------------------------------------------------------

def test_secret_delete_owner_success():
    """secret_delete returns 200 for the owning agent."""
    app = _build_secret_app(secret_owned_by_caller=True)
    with _mock_vault_delete():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.delete(
                    "/v1/tools/secret_delete",
                    params={"secret_id": "sec_" + "A" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 200, resp.text
    assert resp.json() == {}


def test_secret_delete_non_owner_returns_404_secret_not_found():
    """secret_delete returns 404 secret_not_found for a non-owner."""
    app = _build_secret_app(
        agent_id=_AGENT_B_ID,
        secret_exists=True,
        secret_owned_by_caller=False,
    )
    with _mock_vault_delete():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.delete(
                    "/v1/tools/secret_delete",
                    params={"secret_id": "sec_" + "A" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 404
    assert resp.json()["code"] == "mintkey:secret_not_found"


def test_secret_delete_nonexistent_returns_404_secret_not_found():
    """secret_delete returns 404 secret_not_found for a nonexistent secret."""
    app = _build_secret_app(secret_exists=False)
    with _mock_vault_delete():
        async def _inner():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.delete(
                    "/v1/tools/secret_delete",
                    params={"secret_id": "sec_" + "D" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )
        resp = _run(_inner())

    assert resp.status_code == 404
    assert resp.json()["code"] == "mintkey:secret_not_found"


def test_secret_delete_anti_enumeration_not_owned_equals_nonexistent():
    """
    Anti-enumeration: deleting a not-owned secret and a nonexistent secret
    return IDENTICAL status code and code field.
    """
    app_not_owned = _build_secret_app(
        agent_id=_AGENT_B_ID,
        secret_exists=True,
        secret_owned_by_caller=False,
    )
    app_missing = _build_secret_app(secret_exists=False)

    async def _delete(app, secret_id_suffix):
        with _mock_vault_delete():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.delete(
                    "/v1/tools/secret_delete",
                    params={"secret_id": f"sec_{secret_id_suffix}"},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )

    resp_not_owned = _run(_delete(app_not_owned, "A" * 26))
    resp_missing = _run(_delete(app_missing, "E" * 26))

    # EQUALITY assertion
    assert resp_not_owned.status_code == resp_missing.status_code, (
        f"Status mismatch: {resp_not_owned.status_code} vs {resp_missing.status_code}"
    )
    assert resp_not_owned.json()["code"] == resp_missing.json()["code"], (
        f"Code mismatch: {resp_not_owned.json()} vs {resp_missing.json()}"
    )


def test_secret_delete_second_call_is_safe_and_not_found():
    """
    Delete is safe to repeat: the second call changes nothing and answers the
    uniform not-found (404 secret_not_found), never a success (ADR-0035 D2).
    """
    app_first = _build_secret_app(secret_owned_by_caller=True)
    app_second = _build_secret_app(secret_exists=False)

    async def _delete(app):
        with _mock_vault_delete():
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                return await client.delete(
                    "/v1/tools/secret_delete",
                    params={"secret_id": "sec_" + "F" * 26},
                    headers={"Authorization": "Bearer mk_agent_test"},
                )

    resp1 = _run(_delete(app_first))
    resp2 = _run(_delete(app_second))

    assert resp1.status_code == 200
    # Second call: secret already gone → 404 secret_not_found
    assert resp2.status_code == 404
    assert resp2.json()["code"] == "mintkey:secret_not_found"


def test_secret_delete_unauthenticated_returns_401():
    """secret_delete returns 401 when agent_ctx is None."""
    import mcp_server.main as _main_mod
    from mcp_server.tools.discovery import get_agent_context

    app = _main_mod.create_app()

    async def _no_ctx():
        return None

    app.dependency_overrides[get_agent_context] = _no_ctx

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.delete(
                "/v1/tools/secret_delete",
                params={"secret_id": "sec_" + "A" * 26},
            )

    resp = _run(_inner())
    assert resp.status_code == 401


# ---------------------------------------------------------------------------
# Audit payload wire-form assertions (G)
# ---------------------------------------------------------------------------

def test_secret_put_audit_payload_agent_id_is_wire_form():
    """secret_put audit payload must carry agent_id in agent_ wire form."""
    app = _build_secret_app(secret_exists=False)
    captured_payloads: list = []

    async def _capturing_audit_emit(**kwargs):
        captured_payloads.append(kwargs.get("payload", {}))

    with _mock_vault_put():
        with patch("mcp_server.tools.secret_put.audit_emit", side_effect=_capturing_audit_emit):
            async def _inner():
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.post(
                        "/v1/tools/secret_put",
                        json={"name": "my-key", "value": "secret"},
                        headers={"Authorization": "Bearer mk_agent_test"},
                    )
            resp = _run(_inner())

    assert resp.status_code == 200
    assert len(captured_payloads) == 1
    p = captured_payloads[0]
    assert p["agent_id"].startswith("agent_"), f"agent_id not wire form: {p['agent_id']}"
    assert p["secret_id"].startswith("sec_"), f"secret_id not wire form: {p['secret_id']}"
    assert p["name"] == "my-key"
    assert p["version"] == 1
    assert "previous_version" not in p  # create has no previous_version
    # Schema conformance: validate captured payload against canonical schema
    _validate_payload("agent_secret.created", p)


def test_secret_put_update_audit_payload_has_previous_version():
    """secret_put audit payload for update must carry previous_version."""
    app = _build_secret_app(secret_exists=True, existing_version=2)
    captured_payloads: list = []

    async def _capturing_audit_emit(**kwargs):
        captured_payloads.append(kwargs.get("payload", {}))

    with _mock_vault_put():
        with patch("mcp_server.tools.secret_put.audit_emit", side_effect=_capturing_audit_emit):
            async def _inner():
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.post(
                        "/v1/tools/secret_put",
                        json={"name": "my-key", "value": "new-value"},
                        headers={"Authorization": "Bearer mk_agent_test"},
                    )
            resp = _run(_inner())

    assert resp.status_code == 200
    p = captured_payloads[0]
    assert p["version"] == 3
    assert p["previous_version"] == 2
    # Schema conformance: validate captured payload against canonical schema
    _validate_payload("agent_secret.updated", p)


def test_secret_get_audit_payload_reader_agent_id_is_wire_form():
    """secret_get audit payload must carry reader_agent_id in agent_ wire form."""
    app = _build_secret_app(secret_owned_by_caller=True)
    captured_payloads: list = []

    async def _capturing_audit_emit(**kwargs):
        captured_payloads.append(kwargs.get("payload", {}))

    with _mock_vault_get(_PLAINTEXT):
        with patch("mcp_server.tools.secret_get.audit_emit", side_effect=_capturing_audit_emit):
            async def _inner():
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.get(
                        "/v1/tools/secret_get",
                        params={"secret_id": "sec_" + "A" * 26},
                        headers={"Authorization": "Bearer mk_agent_test"},
                    )
            resp = _run(_inner())

    assert resp.status_code == 200
    assert len(captured_payloads) == 1
    p = captured_payloads[0]
    assert p["reader_agent_id"].startswith("agent_"), (
        f"reader_agent_id not wire form: {p['reader_agent_id']}"
    )
    # Schema conformance: validate captured payload against canonical schema
    _validate_payload("agent_secret.read", p)


def test_secret_delete_audit_payload_wire_forms_and_name():
    """secret_delete audit payload must carry wire forms for IDs and include name."""
    app = _build_secret_app(secret_owned_by_caller=True)
    captured_payloads: list = []

    async def _capturing_audit_emit(**kwargs):
        captured_payloads.append(kwargs.get("payload", {}))

    with _mock_vault_delete():
        with patch("mcp_server.tools.secret_delete.audit_emit", side_effect=_capturing_audit_emit):
            async def _inner():
                async with AsyncClient(
                    transport=ASGITransport(app=app), base_url="http://test"
                ) as client:
                    return await client.delete(
                        "/v1/tools/secret_delete",
                        params={"secret_id": "sec_" + "A" * 26},
                        headers={"Authorization": "Bearer mk_agent_test"},
                    )
            resp = _run(_inner())

    assert resp.status_code == 200
    assert len(captured_payloads) == 1
    p = captured_payloads[0]
    assert p["secret_id"].startswith("sec_"), f"secret_id not wire form: {p['secret_id']}"
    assert p["agent_id"].startswith("agent_"), f"agent_id not wire form: {p['agent_id']}"
    assert "name" in p, "name missing from delete audit payload"
    # Schema conformance: validate captured payload against canonical schema
    _validate_payload("agent_secret.deleted", p)


# ---------------------------------------------------------------------------
# Schema conformance tests (H)
# ---------------------------------------------------------------------------

def _load_agent_secret_payload_schema(event_type: str) -> dict:
    """
    Load the payload schema for a given agent_secret* event type from the
    canonical audit-event.schema.json.

    Maps event_type dots/underscores to $defs key: e.g.
      "agent_secret.created" -> "ev_agent_secret_created"
      "agent_secret_grant.revoked" -> "ev_agent_secret_grant_revoked"
    """
    import json
    import pathlib

    schema_path = pathlib.Path(__file__).parents[3] / (
        "docs/architecture/contracts/events/audit-event.schema.json"
    )
    schema = json.loads(schema_path.read_text())
    # Convert event_type to $defs key
    def_key = "ev_" + event_type.replace(".", "_")
    ev_def = schema["$defs"][def_key]
    # Extract payload schema from properties.payload
    return ev_def["properties"]["payload"]


def _validate_payload(event_type: str, payload: dict) -> None:
    """
    Validate payload against the schema $defs for the given event_type.

    Loads the canonical schema and checks:
      1. All required fields are present.
      2. String-typed fields with a pattern regex match their pattern.
      3. No additional properties beyond those declared.
    """
    import json
    import pathlib
    import re

    payload_schema = _load_agent_secret_payload_schema(event_type)
    required = payload_schema.get("required", [])
    properties = payload_schema.get("properties", {})

    schema_path = pathlib.Path(__file__).parents[3] / (
        "docs/architecture/contracts/events/audit-event.schema.json"
    )
    full_schema = json.loads(schema_path.read_text())

    # 1. Required fields present
    for field in required:
        assert field in payload, (
            f"[{event_type}] Required field '{field}' missing from payload: {payload}"
        )

    # 2. Pattern checks for string fields
    for field, value in payload.items():
        if field not in properties:
            continue
        prop_schema = properties[field]
        # Resolve $ref if needed (we only need the pattern from $defs)
        if "$ref" in prop_schema:
            ref_key = prop_schema["$ref"].split("/")[-1]
            prop_schema = full_schema["$defs"].get(ref_key, prop_schema)
        pattern = prop_schema.get("pattern")
        if pattern and isinstance(value, str):
            assert re.match(pattern, value), (
                f"[{event_type}] Field '{field}' value {value!r} "
                f"does not match pattern {pattern!r}"
            )

    # 3. No additional properties (schema has additionalProperties: false)
    if payload_schema.get("additionalProperties") is False:
        for field in payload:
            assert field in properties, (
                f"[{event_type}] Unexpected field '{field}' in payload: {payload}"
            )


@pytest.mark.parametrize("event_type,payload", [
    (
        "agent_secret.created",
        {
            "secret_id": "sec_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "agent_id": "agent_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "name": "my-secret",
            "version": 1,
        },
    ),
    (
        "agent_secret.updated",
        {
            "secret_id": "sec_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "agent_id": "agent_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "name": "my-secret",
            "version": 2,
            "previous_version": 1,
        },
    ),
    (
        "agent_secret.read",
        {
            "secret_id": "sec_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "version": 1,
            "reader_agent_id": "agent_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "access": "owner",
        },
    ),
    (
        "agent_secret.deleted",
        {
            "secret_id": "sec_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "agent_id": "agent_AAAAAAAAAAAAAAAAAAAAAAAAA1",
            "name": "my-secret",
        },
    ),
])
def test_mcp_audit_payload_schema_conformance(event_type, payload):
    """Each agent_secret* payload must conform to the canonical schema $defs."""
    _validate_payload(event_type, payload)


# ===========================================================================
# ADR-0035 — lookup by name, name filter on the list, owner_agent_id
# ===========================================================================

_GET = "/v1/tools/secret_get"
_DELETE = "/v1/tools/secret_delete"
_LIST = "/v1/tools/secret_list"
_SOME_SEC = "sec_" + "A" * 26


def _wire(db_id: str, prefix: str = "sec") -> str:
    return db_uuid_to_wire(db_id, prefix)


def _lookups(app, key: str) -> list[tuple[str, dict]]:
    """Logged statements whose bound parameters include `key`."""
    return [(s, p) for s, p in app.state.sql_log if key in p]


def _delete_statements(app) -> list[dict]:
    return [
        p for s, p in app.state.sql_log
        if s.lstrip().upper().startswith("DELETE FROM AGENT_SECRETS")
    ]


# ---------------------------------------------------------------------------
# secret_get by name
# ---------------------------------------------------------------------------

def test_secret_get_by_name_returns_the_callers_own_secret():
    mine = _secret(_AGENT_A_ID)
    app = _build_secret_app(store=[mine])
    with _vault() as (get_mock, _del):
        resp = _call(app, "GET", _GET, params={"name": "db-password"})

    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["value"] == _PLAINTEXT.decode()
    assert data["access"] == "owner"
    assert data["name"] == "db-password"
    assert data["version"] == 1
    assert data["secret_id"] == _wire(mine["id"])
    get_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])

    # The lookup is bound to the caller and the tenant, and never reads grants.
    (stmt, bound), = _lookups(app, "gname")
    assert bound["gnagent"] == _AGENT_A_ID
    assert bound["gntid"] == _TENANT_ID
    assert bound["gname"] == "db-password"
    assert "agent_secret_grants" not in stmt


def test_secret_get_by_name_two_agents_same_name_returns_the_callers_own():
    theirs = _secret(_AGENT_A_ID)
    mine = _secret(_AGENT_B_ID)
    app = _build_secret_app(agent_id=_AGENT_B_ID, store=[theirs, mine])
    with _vault() as (get_mock, _del):
        resp = _call(app, "GET", _GET, params={"name": "db-password"})

    assert resp.status_code == 200, resp.text
    assert resp.json()["secret_id"] == _wire(mine["id"])
    get_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])


def test_secret_get_by_name_of_another_agents_secret_is_404_identical_to_missing():
    """A shared secret is read by id only: by name it answers like a missing name."""
    theirs = _secret(_AGENT_A_ID)
    # B holds a share grant on A's secret (honoured on the by-id path only)
    app_shared = _build_secret_app(
        agent_id=_AGENT_B_ID, store=[theirs],
        secret_owned_by_caller=False, grant_exists=True,
    )
    app_missing = _build_secret_app(agent_id=_AGENT_B_ID, store=[])
    with _vault() as (get_mock, _del):
        shared = _call(app_shared, "GET", _GET, params={"name": "db-password"})
        missing = _call(app_missing, "GET", _GET, params={"name": "db-password"})

    assert shared.status_code == 404 and missing.status_code == 404
    assert shared.json()["code"] == "mintkey:secret_not_found"
    assert shared.content == missing.content
    assert shared.headers["content-type"] == missing.headers["content-type"]
    get_mock.assert_not_awaited()


def test_secret_get_by_name_answers_like_by_id_for_a_missing_secret():
    app = _build_secret_app(secret_exists=False, store=[])
    with _vault(None):
        by_name = _call(app, "GET", _GET, params={"name": "nope"})
        by_id = _call(app, "GET", _GET, params={"secret_id": _SOME_SEC})
    assert by_name.status_code == by_id.status_code == 404
    assert by_name.content == by_id.content


@pytest.mark.parametrize("params", [
    {"secret_id": _SOME_SEC, "name": "db-password"},
    {},
    {"secret_id": "", "name": ""},
    {"secret_id": ""},
    {"name": ""},
])
def test_secret_get_requires_exactly_one_identifier(params):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault() as (get_mock, _del):
        resp = _call(app, "GET", _GET, params=params)

    assert resp.status_code == 422, resp.text
    assert resp.json()["code"] == "mintkey:invalid_argument"
    get_mock.assert_not_awaited()
    assert not _lookups(app, "gname") and not _lookups(app, "gsecret")


def test_secret_get_empty_secret_id_with_a_name_reads_by_name():
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault():
        resp = _call(app, "GET", _GET, params={"secret_id": "", "name": "db-password"})
    assert resp.status_code == 200, resp.text


@pytest.mark.parametrize("bad_id", ["not-a-secret-id", "sec_!!!", "agent_" + "A" * 26])
def test_secret_get_malformed_secret_id_is_still_the_uniform_404(bad_id):
    app = _build_secret_app()
    with _vault():
        resp = _call(app, "GET", _GET, params={"secret_id": bad_id})
    assert resp.status_code == 404
    assert resp.json()["code"] == "mintkey:secret_not_found"


def test_secret_get_by_name_audit_payload_is_identifier_only():
    mine = _secret(_AGENT_A_ID)
    app = _build_secret_app(store=[mine])
    captured: list = []

    async def _capture(**kwargs):
        captured.append(kwargs)

    with _vault(), patch("mcp_server.tools.secret_get.audit_emit", side_effect=_capture):
        resp = _call(app, "GET", _GET, params={"name": "db-password"})

    assert resp.status_code == 200, resp.text
    (call,) = captured
    assert call["event_type"] == "agent_secret.read"
    assert call["target_id"] == uuid.UUID(mine["id"])
    p = call["payload"]
    assert set(p) == {"secret_id", "version", "reader_agent_id", "access"}
    assert p["secret_id"] == _wire(mine["id"])
    assert _PLAINTEXT.decode() not in str(p)
    _validate_payload("agent_secret.read", p)


# ---------------------------------------------------------------------------
# secret_delete by name
# ---------------------------------------------------------------------------

def test_secret_delete_by_name_deletes_the_callers_row_only():
    theirs = _secret(_AGENT_A_ID)
    mine = _secret(_AGENT_B_ID)
    app = _build_secret_app(agent_id=_AGENT_B_ID, store=[theirs, mine])
    captured: list = []

    async def _capture(**kwargs):
        captured.append(kwargs)

    with _vault() as (_get, del_mock), patch(
        "mcp_server.tools.secret_delete.audit_emit", side_effect=_capture
    ):
        resp = _call(app, "DELETE", _DELETE, params={"name": "db-password"})

    assert resp.status_code == 200, resp.text
    assert resp.json() == {}
    # The resolved row's id reaches the vault, the DELETE and the audit event.
    del_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])
    (deleted,) = _delete_statements(app)
    assert deleted["dsecret"] == mine["id"]
    (call,) = captured
    assert call["event_type"] == "agent_secret.deleted"
    assert call["target_id"] == uuid.UUID(mine["id"])
    p = call["payload"]
    assert p["secret_id"] == _wire(mine["id"])
    assert p["name"] == "db-password"
    assert p["agent_id"] == _wire(_AGENT_B_ID, "agent")
    _validate_payload("agent_secret.deleted", p)

    # The lookup is bound to the caller and the tenant.
    (_stmt, bound), = _lookups(app, "dname")
    assert bound["dnagent"] == _AGENT_B_ID
    assert bound["dntid"] == _TENANT_ID


def test_secret_delete_by_name_of_another_agents_secret_is_404_and_deletes_nothing():
    theirs = _secret(_AGENT_A_ID)
    app_other = _build_secret_app(agent_id=_AGENT_B_ID, store=[theirs])
    app_missing = _build_secret_app(agent_id=_AGENT_B_ID, store=[])
    captured: list = []

    async def _capture(**kwargs):
        captured.append(kwargs)

    with _vault() as (_get, del_mock), patch(
        "mcp_server.tools.secret_delete.audit_emit", side_effect=_capture
    ):
        other = _call(app_other, "DELETE", _DELETE, params={"name": "db-password"})
        missing = _call(app_missing, "DELETE", _DELETE, params={"name": "db-password"})

    assert other.status_code == 404 and missing.status_code == 404
    assert other.json()["code"] == "mintkey:secret_not_found"
    assert other.content == missing.content
    del_mock.assert_not_awaited()
    assert not _delete_statements(app_other)
    assert captured == []


def test_secret_delete_by_name_second_call_is_404_and_emits_nothing():
    app = _build_secret_app(store=[])
    captured: list = []

    async def _capture(**kwargs):
        captured.append(kwargs)

    with _vault() as (_get, del_mock), patch(
        "mcp_server.tools.secret_delete.audit_emit", side_effect=_capture
    ):
        resp = _call(app, "DELETE", _DELETE, params={"name": "db-password"})

    assert resp.status_code == 404
    assert resp.json()["code"] == "mintkey:secret_not_found"
    del_mock.assert_not_awaited()
    assert captured == []


@pytest.mark.parametrize("params", [
    {"secret_id": _SOME_SEC, "name": "db-password"},
    {},
    {"secret_id": "", "name": ""},
])
def test_secret_delete_requires_exactly_one_identifier(params):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault() as (_get, del_mock):
        resp = _call(app, "DELETE", _DELETE, params=params)

    assert resp.status_code == 422, resp.text
    assert resp.json()["code"] == "mintkey:invalid_argument"
    del_mock.assert_not_awaited()
    assert not _delete_statements(app)
    assert not _lookups(app, "dname") and not _lookups(app, "dsecret")


# ---------------------------------------------------------------------------
# No key = 401, whatever the arguments
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("params", [
    {"name": "db-password"},
    {"secret_id": _SOME_SEC},
    {},
    {"secret_id": _SOME_SEC, "name": "db-password"},
])
@pytest.mark.parametrize("method,path", [("GET", _GET), ("DELETE", _DELETE)])
def test_secret_get_and_delete_without_a_key_are_401_whatever_the_arguments(
    method, path, params
):
    app = _build_unauth_app()

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.request(method, path, params=params)

    resp = _run(_inner())
    assert resp.status_code == 401
    assert resp.json() == {"code": "mintkey:auth_required"}


def test_secret_list_with_a_name_but_without_a_key_is_401():
    app = _build_unauth_app()

    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.get(_LIST, params={"name": "db-password"})

    assert _run(_inner()).status_code == 401


# ---------------------------------------------------------------------------
# secret_list: name filter and owner_agent_id
# ---------------------------------------------------------------------------

def _list_statement(app) -> tuple[str, dict]:
    (stmt, bound), = _lookups(app, "lagent")
    return stmt, bound


@pytest.mark.parametrize("with_after", [False, True])
def test_secret_list_name_filter_is_in_both_union_branches(with_after):
    app = _build_secret_app(list_rows=[])
    params = {"name": "db-password", "limit": 5}
    if with_after:
        params["after"] = _SOME_SEC
    resp = _call(app, "GET", _LIST, params=params)

    assert resp.status_code == 200, resp.text
    stmt, bound = _list_statement(app)
    assert len(re.findall(r"s\.name\s*=\s*:\w+", stmt)) == 2
    assert len(re.findall(r"s\.id\s*>\s*:\w+", stmt)) == (2 if with_after else 0)
    assert list(bound.values()).count("db-password") == 2
    assert bound["llimit"] == 6
    assert None not in bound.values()


def test_secret_list_without_name_has_no_name_predicate_and_binds_no_null():
    app = _build_secret_app(list_rows=[])
    resp = _call(app, "GET", _LIST)

    assert resp.status_code == 200, resp.text
    stmt, bound = _list_statement(app)
    assert not re.search(r"s\.name\s*=", stmt)
    assert None not in bound.values()


def test_secret_list_selects_the_owner_in_both_branches():
    app = _build_secret_app(list_rows=[])
    _call(app, "GET", _LIST)
    stmt, _bound = _list_statement(app)
    assert len(re.findall(r"agent_id\s+AS\s+owner_agent_id", stmt)) == 2


def test_secret_list_items_carry_owner_agent_id():
    import datetime

    def _row(owner: str, access: str):
        return _make_row(
            id=str(uuid.uuid4()), name="same-name", version=1, size_bytes=3,
            content_type=None, access=access, owner_agent_id=owner,
            created_at=datetime.datetime(2026, 1, 1),
            updated_at=datetime.datetime(2026, 1, 1),
        )

    third_agent = str(uuid.uuid4())
    app = _build_secret_app(list_rows=[
        _row(_AGENT_A_ID, "owner"),
        _row(_AGENT_B_ID, "shared"),
        _row(third_agent, "shared"),
    ])
    resp = _call(app, "GET", _LIST, params={"name": "same-name"})

    assert resp.status_code == 200, resp.text
    items = resp.json()["secrets"]
    assert [i["owner_agent_id"] for i in items] == [
        _wire(_AGENT_A_ID, "agent"), _wire(_AGENT_B_ID, "agent"), _wire(third_agent, "agent"),
    ]
    assert all(i["owner_agent_id"].startswith("agent_") for i in items)
    assert not any("tenant_id" in i for i in items)


# ---------------------------------------------------------------------------
# JSON-RPC paths (tools/call loops back to the REST handlers above)
# ---------------------------------------------------------------------------

def _rpc(app, tool: str, arguments: dict) -> dict:
    async def _inner():
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post(
                "/mcp",
                json={
                    "jsonrpc": "2.0", "id": 1, "method": "tools/call",
                    "params": {"name": tool, "arguments": arguments},
                },
                headers={"Authorization": "Bearer mk_agent_test"},
            )
    body = _run(_inner()).json()
    assert "result" in body, body
    return body["result"]


def test_jsonrpc_secret_get_by_name():
    mine = _secret(_AGENT_A_ID)
    app = _build_secret_app(store=[mine])
    with _vault() as (get_mock, _del):
        result = _rpc(app, "secret_get", {"name": "db-password"})

    assert result.get("isError") is not True, result
    assert _PLAINTEXT.decode() in result["content"][0]["text"]
    get_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])


def test_jsonrpc_secret_get_by_secret_id_still_works():
    app = _build_secret_app(store=[])
    with _vault() as (get_mock, _del):
        result = _rpc(app, "secret_get", {"secret_id": _SOME_SEC})

    assert result.get("isError") is not True, result
    assert _PLAINTEXT.decode() in result["content"][0]["text"]


@pytest.mark.parametrize("arguments", [
    {},
    {"secret_id": _SOME_SEC, "name": "db-password"},
    {"secret_id": "", "name": ""},
])
@pytest.mark.parametrize("tool", ["secret_get", "secret_delete"])
def test_jsonrpc_secret_get_and_delete_need_exactly_one_identifier(tool, arguments):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault() as (get_mock, del_mock):
        result = _rpc(app, tool, arguments)

    assert result["isError"] is True
    assert "mintkey:invalid_argument" in result["content"][0]["text"]
    get_mock.assert_not_awaited()
    del_mock.assert_not_awaited()


def test_jsonrpc_secret_delete_by_name():
    mine = _secret(_AGENT_A_ID)
    app = _build_secret_app(store=[mine])
    with _vault() as (_get, del_mock):
        result = _rpc(app, "secret_delete", {"name": "db-password"})

    assert result.get("isError") is not True, result
    del_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])


def test_jsonrpc_secret_delete_by_secret_id_still_works():
    app = _build_secret_app(secret_owned_by_caller=True)
    with _vault() as (_get, del_mock):
        result = _rpc(app, "secret_delete", {"secret_id": _SOME_SEC})

    assert result.get("isError") is not True, result
    del_mock.assert_awaited_once()


def test_jsonrpc_secret_list_forwards_the_name_filter():
    app = _build_secret_app(list_rows=[])
    result = _rpc(app, "secret_list", {"name": "db-password", "limit": 3})

    assert result.get("isError") is not True, result
    _stmt, bound = _list_statement(app)
    assert list(bound.values()).count("db-password") == 2
    assert bound["llimit"] == 4


# ===========================================================================
# Fix round 1 — F1 name validation, F2 SQL predicates, F3 JSON-RPC types
# ===========================================================================

def _assert_predicates(stmt: str, bound: dict, predicates: dict[str, tuple[str, object]]) -> None:
    """Each `column = :bind` predicate is in the SQL text AND its bind carries the value."""
    for column, (bind, value) in predicates.items():
        assert re.search(rf"{column}\s*=\s*:{bind}\b", stmt), f"{column} = :{bind} missing from: {stmt}"
        assert bound[bind] == value, f"{bind} is {bound[bind]!r}, expected {value!r}"


def _tenant_context_precedes(app, lookup_key: str) -> None:
    """set_tenant_context (set_config app.current_tenant) ran before the by-name lookup."""
    log = app.state.sql_log
    lookup_at = next(i for i, (_s, p) in enumerate(log) if lookup_key in p)
    contexts = [
        i for i, (s, p) in enumerate(log)
        if "set_config('app.current_tenant'" in s and p.get("tid") == _TENANT_ID
    ]
    assert contexts and contexts[0] < lookup_at, f"tenant context not set before the lookup: {log}"


def test_secret_get_by_name_sql_binds_name_agent_and_tenant_and_labels_owner():
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault():
        resp = _call(app, "GET", _GET, params={"name": "db-password"})
    assert resp.status_code == 200, resp.text
    (stmt, bound), = _lookups(app, "gname")
    _assert_predicates(stmt, bound, {
        r"s\.name": ("gname", "db-password"),
        r"s\.agent_id": ("gnagent", _AGENT_A_ID),
        r"s\.tenant_id": ("gntid", _TENANT_ID),
    })
    assert "'owner' AS access" in stmt
    assert "agent_secret_grants" not in stmt
    _tenant_context_precedes(app, "gname")


def test_secret_delete_by_name_sql_binds_name_agent_and_tenant():
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault():
        resp = _call(app, "DELETE", _DELETE, params={"name": "db-password"})
    assert resp.status_code == 200, resp.text
    (stmt, bound), = _lookups(app, "dname")
    _assert_predicates(stmt, bound, {
        r"name": ("dname", "db-password"),
        r"tenant_id": ("dntid", _TENANT_ID),
        r"agent_id": ("dnagent", _AGENT_A_ID),
    })
    assert "agent_secret_grants" not in stmt
    _tenant_context_precedes(app, "dname")


def test_secret_delete_empty_secret_id_with_a_name_deletes_by_name():
    mine = _secret(_AGENT_A_ID)
    app = _build_secret_app(store=[mine])
    with _vault() as (_get, del_mock):
        resp = _call(app, "DELETE", _DELETE, params={"secret_id": "", "name": "db-password"})
    assert resp.status_code == 200, resp.text
    del_mock.assert_awaited_once_with(tenant_id=_TENANT_ID, secret_id=mine["id"])


@pytest.mark.parametrize("params", [{"secret_id": ""}, {"name": ""}])
def test_secret_delete_one_empty_identifier_alone_is_422(params):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault() as (_get, del_mock):
        resp = _call(app, "DELETE", _DELETE, params=params)
    assert resp.status_code == 422
    assert resp.json()["code"] == "mintkey:invalid_argument"
    del_mock.assert_not_awaited()


def test_secret_list_labels_owned_and_shared_rows_in_the_sql():
    app = _build_secret_app(list_rows=[])
    _call(app, "GET", _LIST)
    stmt, _bound = _list_statement(app)
    assert stmt.count("'owner' AS access") == 1
    assert stmt.count("'shared' AS access") == 1


# --- F1: a name that secret_put could never have stored never reaches the database

_BAD_NAMES = ["\x00", "a\x00b", "x" * 129, "pässword", "has space"]


@pytest.mark.parametrize("bad_name", _BAD_NAMES)
@pytest.mark.parametrize("method,path", [("GET", _GET), ("DELETE", _DELETE)])
def test_secret_get_and_delete_with_an_invalid_name_are_the_uniform_404(method, path, bad_name):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    app_missing = _build_secret_app(store=[])
    with _vault() as (get_mock, del_mock):
        resp = _call(app, method, path, params={"name": bad_name})
        missing = _call(app_missing, method, path, params={"name": "valid-but-missing"})

    assert resp.status_code == 404
    assert resp.content == missing.content
    get_mock.assert_not_awaited()
    del_mock.assert_not_awaited()
    assert not _lookups(app, "gname") and not _lookups(app, "dname")
    assert not _delete_statements(app)
    assert app.state.sql_log == [], "an invalid name must not touch the database"


@pytest.mark.parametrize("bad_name", _BAD_NAMES)
def test_secret_list_with_an_invalid_name_is_the_empty_page(bad_name):
    app = _build_secret_app(list_rows=[_make_row(id=str(uuid.uuid4()))])
    resp = _call(app, "GET", _LIST, params={"name": bad_name})
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"secrets": [], "next_cursor": None}
    assert not _lookups(app, "lagent"), "an invalid name must not reach the list query"


def test_secret_list_with_an_empty_name_means_no_filter():
    app = _build_secret_app(list_rows=[])
    resp = _call(app, "GET", _LIST, params={"name": ""})
    assert resp.status_code == 200
    stmt, bound = _list_statement(app)
    assert not re.search(r"s\.name\s*=", stmt)
    assert None not in bound.values()


@pytest.mark.parametrize("tool", ["secret_get", "secret_delete", "secret_list"])
def test_jsonrpc_nul_byte_in_name(tool):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)], list_rows=[])
    with _vault() as (get_mock, del_mock):
        result = _rpc(app, tool, {"name": "\x00"})
    get_mock.assert_not_awaited()
    del_mock.assert_not_awaited()
    if tool == "secret_list":
        assert result.get("isError") is not True, result
        assert not _lookups(app, "lagent")
    else:
        assert result["isError"] is True
        assert "mintkey:secret_not_found" in result["content"][0]["text"]
        assert app.state.sql_log == []


# --- F3: JSON-RPC identifiers must be strings

@pytest.mark.parametrize("value", [["a", "b"], 5, {"x": 1}, True])
@pytest.mark.parametrize("key", ["secret_id", "name"])
@pytest.mark.parametrize("tool", ["secret_get", "secret_delete"])
def test_jsonrpc_non_string_identifier_is_422_and_calls_nothing(tool, key, value):
    app = _build_secret_app(store=[_secret(_AGENT_A_ID, name="b")])
    with _vault() as (get_mock, del_mock):
        result = _rpc(app, tool, {key: value})
    assert result["isError"] is True
    assert "mintkey:invalid_argument" in result["content"][0]["text"]
    get_mock.assert_not_awaited()
    del_mock.assert_not_awaited()
    assert app.state.sql_log == []
    assert not _delete_statements(app)


def test_jsonrpc_non_string_identifier_next_to_a_valid_one_is_422():
    app = _build_secret_app(store=[_secret(_AGENT_A_ID)])
    with _vault() as (_get, del_mock):
        result = _rpc(app, "secret_delete", {"secret_id": _SOME_SEC, "name": ["db-password"]})
    assert result["isError"] is True
    assert "mintkey:invalid_argument" in result["content"][0]["text"]
    del_mock.assert_not_awaited()


@pytest.mark.parametrize("value", [["a", "b"], 5, {"x": 1}])
def test_jsonrpc_secret_list_non_string_name_is_422_and_lists_nothing(value):
    app = _build_secret_app(list_rows=[])
    result = _rpc(app, "secret_list", {"name": value})
    assert result["isError"] is True
    assert "mintkey:invalid_argument" in result["content"][0]["text"]
    assert not _lookups(app, "lagent")
