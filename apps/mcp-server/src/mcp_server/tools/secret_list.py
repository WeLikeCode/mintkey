"""
MCP secret_list tool.

GET /v1/tools/secret_list[?after=sec_…&limit=N&name=<name>]

Returns metadata for all secrets the calling agent owns plus all secrets
shared with it. Never returns secret values. The optional name is an
exact-match filter over both sets; it combines with after and limit. Each item
carries owner_agent_id (agent_ wire form) so shared secrets of the same name
can be told apart (ADR-0035).

Pagination: cursor-based (ordered by UUID PK — stable but not time-ordered,
since IDs are random UUIDv4 values).

Source: ADR-0025, ADR-0035; tools.yaml secret_list schema; design.md D3.
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from mintkey_models.tenant_ctx import set_tenant_context
from mcp_server.db.session import get_db_session
from mcp_server.tools.discovery import get_agent_context
from mcp_server.tools.secret_put import NAME_RE
from mcp_server.utils.wire_ids import db_uuid_to_wire, wire_to_db_uuid

router = APIRouter(prefix="/v1/tools")


@router.get("/secret_list")
async def secret_list(
    request: Request,
    after: Optional[str] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    name: Optional[str] = Query(default=None),
    session: AsyncSession = Depends(get_db_session),
    agent_ctx: Optional[dict] = Depends(get_agent_context),
) -> JSONResponse:
    """
    List metadata for owned + shared secrets.

    Parameters
    ----------
    after : str, optional
        Pagination cursor — sec_ wire ID from previous page (exclusive).
    limit : int
        Page size (1–200, default 50).
    name : str, optional
        Exact-match filter on the secret name (owned and shared).
    """
    if agent_ctx is None:
        return JSONResponse(status_code=401, content={"code": "mintkey:auth_required"})

    agent_id: str = agent_ctx["agent_id"]
    tenant_id: str = agent_ctx["tenant_id"]

    # Resolve pagination cursor
    after_uuid: str | None = None
    if after is not None:
        if not after.startswith("sec_"):
            return JSONResponse(
                status_code=422,
                content={
                    "code": "mintkey:invalid_argument",
                    "title": "after cursor must be a sec_ wire ID",
                },
            )
        try:
            after_uuid = wire_to_db_uuid(after, "sec")
            uuid.UUID(after_uuid)
        except (ValueError, AttributeError):
            return JSONResponse(
                status_code=422,
                content={
                    "code": "mintkey:invalid_argument",
                    "title": "after cursor is malformed",
                },
            )

    # A name secret_put could never have stored matches nothing: the empty page,
    # without touching the database. An empty name means no filter.
    if name and not NAME_RE.fullmatch(name):
        return JSONResponse(status_code=200, content={"secrets": [], "next_cursor": None})

    await set_tenant_context(session, tenant_id)

    # Fetch owned + shared in one union query, ordered by id (UUID PK order).
    # The cursor and the optional name filter are appended to BOTH branches;
    # a filter that is not given adds no predicate and binds no NULL.
    owner_extra = shared_extra = ""
    params: dict = {
        "lagent": agent_id,
        "ltid": tenant_id,
        "lagent2": agent_id,
        "ltid2": tenant_id,
        "llimit": limit + 1,
    }
    if after_uuid is not None:
        owner_extra += " AND s.id > :lafter"
        shared_extra += " AND s.id > :lafter2"
        params["lafter"] = params["lafter2"] = after_uuid
    if name:
        owner_extra += " AND s.name = :lname"
        shared_extra += " AND s.name = :lname2"
        params["lname"] = params["lname2"] = name

    # Built only from literals (tests/acceptance/test_no_sql_injection.py)
    sql = (
        "SELECT s.id, s.name, s.version, s.size_bytes, s.content_type,"
        "       s.created_at, s.updated_at, s.agent_id AS owner_agent_id,"
        "       'owner' AS access"
        " FROM agent_secrets s"
        " WHERE s.agent_id = :lagent AND s.tenant_id = :ltid"
    )
    sql += owner_extra
    sql += (
        " UNION ALL"
        " SELECT s.id, s.name, s.version, s.size_bytes, s.content_type,"
        "        s.created_at, s.updated_at, s.agent_id AS owner_agent_id,"
        "        'shared' AS access"
        " FROM agent_secrets s"
        " JOIN agent_secret_grants g ON g.secret_id = s.id"
        " WHERE g.recipient_agent_id = :lagent2 AND g.tenant_id = :ltid2"
    )
    sql += shared_extra
    sql += " ORDER BY id LIMIT :llimit"

    result = await session.execute(text(sql), params)

    rows = result.fetchall()

    has_more = len(rows) > limit
    page_rows = rows[:limit]

    secrets = []
    for row in page_rows:
        row_id = str(row.id)
        wire = db_uuid_to_wire(row_id, "sec")
        item: dict = {
            "secret_id": wire,
            "name": row.name,
            "version": int(row.version),
            "size_bytes": int(row.size_bytes) if row.size_bytes is not None else 0,
            "content_type": row.content_type,
            "access": row.access,
            "owner_agent_id": db_uuid_to_wire(str(row.owner_agent_id), "agent"),
            "created_at": row.created_at.isoformat() if row.created_at else None,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        secrets.append(item)

    next_cursor: str | None = None
    if has_more and page_rows:
        last_id = str(page_rows[-1].id)
        next_cursor = db_uuid_to_wire(last_id, "sec")

    return JSONResponse(
        status_code=200,
        content={"secrets": secrets, "next_cursor": next_cursor},
    )
