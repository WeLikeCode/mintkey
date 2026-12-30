"""Operator access-request routes (``/v1/tenants/{tenant_id}/access-requests``).

An operator lists and reads the tenant's requests, and approves or denies one.
The rules live once in ``admin_api.services.access_requests``; these routes
decode the wire ids, check the query and body fields, bind the path's tenant and
answer the flat operator error body (design D1, D3, D4, D5, D6).

Source: openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md
  — The operator request routes
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Final, TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.sessions import get_session_context, require_tenant_session
from admin_api.db.deps import get_db_session
from admin_api.services.access_requests import (
    AccessRequestError,
    check_decision_ttl,
    decide_access_request,
    get_access_request,
    list_access_requests,
)
from admin_api.services.agent_grants import decode_wire_id
from admin_api.services.grants import Grantor
from mintkey_models.tenant_ctx import set_tenant_context

router = APIRouter(prefix="/v1/tenants/{tenant_id}/access-requests")

_STATUSES: Final = frozenset(
    {"pending", "approved", "denied", "cancelled", "expired"}
)

_INVALID_ID_TITLE: Final = "Invalid id"
_INVALID_BODY_TITLE: Final = "Invalid request body"

_T = TypeVar("_T")


async def _audit_rule(
    rule: Callable[..., Awaitable[_T]], *args: Any, **kwargs: Any
) -> _T:
    """Run a rule of ``admin_api.services.access_requests``.

    Every state-changing rule writes its own ``access_request.*`` event (D1),
    so a handler that reaches this helper is an audited write handler.
    """
    return await rule(*args, **kwargs)


def _error_body(exc: AccessRequestError) -> dict[str, Any]:
    """The flat operator error body of a rule refusal (design D5)."""
    return {
        "mintkey:code": exc.code,
        "title": exc.title,
        **exc.detail,
    }


def _error_response(exc: AccessRequestError) -> JSONResponse:
    """Answer a rule refusal in the flat operator convention (design D5)."""
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc))


def _invalid_id(field: str) -> AccessRequestError:
    """The 422 refusal of an id that does not decode."""
    return AccessRequestError(
        422, "invalid_id", _INVALID_ID_TITLE, field=field
    )


def _invalid_body() -> AccessRequestError:
    """The 422 refusal of a bad query parameter."""
    return AccessRequestError(422, "validation_failed", _INVALID_BODY_TITLE)


def _status_filter(value: str | None) -> str | None:
    """Check a status filter: ``all`` means no filter, else one of the five."""
    if value is None or value == "all":
        return None
    if value in _STATUSES:
        return value
    raise _invalid_body()


def _agent_filter(value: str | None, field: str) -> str | None:
    """Decode a wire-form agent filter to the database uuid text."""
    if value is None:
        return None
    decoded = decode_wire_id(value, "agent")
    if decoded is None:
        raise _invalid_id(field)
    return decoded


def _service_filter(value: str | None) -> str | None:
    """Check the operator ``service_id`` filter: a decodable ``svc_`` id only."""
    if value is None:
        return None
    if decode_wire_id(value, "svc") is None:
        raise _invalid_id("service_id")
    return value


def _request_id(value: str) -> str:
    """Decode an ``areq_`` wire id to the database uuid text."""
    decoded = decode_wire_id(value, "areq")
    if decoded is None:
        raise _invalid_id("request_id")
    return decoded


def _decider(context: Any) -> Grantor:
    """The operator behind the session, with no id when there is no context."""
    operator_id = getattr(context, "operator_id", None)
    return Grantor(
        "operator", str(operator_id) if operator_id is not None else None
    )


class ApproveRequest(BaseModel):
    """The approve body: the declared fields only, extra keys refused."""

    model_config = ConfigDict(extra="forbid")

    ttl_seconds: object = None
    note: str | None = None


class DenyRequest(BaseModel):
    """The deny body: the declared fields only, extra keys refused."""

    model_config = ConfigDict(extra="forbid")

    note: str | None = None


@router.get("")
async def list_tenant_access_requests(
    tenant_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_db_session, scope="function"),
    _authz: None = Depends(require_tenant_session),
) -> JSONResponse:
    """List the tenant's requests, filtered by status, ids or service (200)."""
    try:
        status = _status_filter(request.query_params.get("status"))
        service_ref = _service_filter(request.query_params.get("service_id"))
        requester_agent_id = _agent_filter(
            request.query_params.get("requester_agent_id"),
            "requester_agent_id",
        )
        owner_agent_id = _agent_filter(
            request.query_params.get("owner_agent_id"), "owner_agent_id"
        )
    except AccessRequestError as exc:
        return _error_response(exc)

    await set_tenant_context(session, tenant_id)
    try:
        views = await list_access_requests(
            session,
            tenant_id=tenant_id,
            now=datetime.now(timezone.utc),
            requester_agent_id=requester_agent_id,
            owner_agent_id=owner_agent_id,
            service_ref=service_ref,
            status=status,
        )
    except AccessRequestError as exc:
        return _error_response(exc)
    return JSONResponse(
        status_code=200, content={"access_requests": views}
    )


@router.get("/{request_id}")
async def get_tenant_access_request(
    tenant_id: UUID,
    request_id: str,
    session: AsyncSession = Depends(get_db_session, scope="function"),
    _authz: None = Depends(require_tenant_session),
) -> JSONResponse:
    """Return one request of the tenant (200) or 404."""
    try:
        db_id = _request_id(request_id)
    except AccessRequestError as exc:
        return _error_response(exc)

    await set_tenant_context(session, tenant_id)
    try:
        view = await get_access_request(
            session,
            tenant_id=tenant_id,
            request_id=db_id,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        return _error_response(exc)
    return JSONResponse(status_code=200, content=view)


@router.post("/{request_id}/approve")
async def approve_tenant_access_request(
    tenant_id: UUID,
    request_id: str,
    body: ApproveRequest,
    session: AsyncSession = Depends(get_db_session, scope="function"),
    _authz: None = Depends(require_tenant_session),
    context: Any = Depends(get_session_context),
) -> JSONResponse:
    """Approve a pending request, creating its grant (200)."""
    try:
        ttl_seconds = check_decision_ttl(body.ttl_seconds)
    except AccessRequestError as exc:
        return _error_response(exc)

    try:
        db_id = _request_id(request_id)
    except AccessRequestError as exc:
        return _error_response(exc)

    await set_tenant_context(session, tenant_id)
    try:
        view = await _audit_rule(
            decide_access_request,
            session,
            tenant_id=tenant_id,
            request_id=db_id,
            decision="approve",
            decider=_decider(context),
            ttl_seconds=ttl_seconds,
            note=body.note,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        return _error_response(exc)
    return JSONResponse(status_code=200, content=view)


@router.post("/{request_id}/deny")
async def deny_tenant_access_request(
    tenant_id: UUID,
    request_id: str,
    body: DenyRequest,
    session: AsyncSession = Depends(get_db_session, scope="function"),
    _authz: None = Depends(require_tenant_session),
    context: Any = Depends(get_session_context),
) -> JSONResponse:
    """Deny a pending request (200)."""
    try:
        db_id = _request_id(request_id)
    except AccessRequestError as exc:
        return _error_response(exc)

    await set_tenant_context(session, tenant_id)
    try:
        view = await _audit_rule(
            decide_access_request,
            session,
            tenant_id=tenant_id,
            request_id=db_id,
            decision="deny",
            decider=_decider(context),
            ttl_seconds=None,
            note=body.note,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        return _error_response(exc)
    return JSONResponse(status_code=200, content=view)
