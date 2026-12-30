"""Agent access-request routes (``/v1/agent/access-requests``).

Every agent asks for access to a service of its tenant, lists and cancels its
own requests; a publisher lists the requests of the services it owns and
decides them. The rules live once in ``admin_api.services.access_requests``;
these routes validate the wire bodies and queries, bind the caller and answer
the views (design D1, D3, D5, D6).

Source: openspec/changes/agent-access-requests/specs/agent-access-request-routes/spec.md
  — The agent request routes
"""

from __future__ import annotations

import re
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from typing import Any, Final, TypeVar

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, StrictInt, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from admin_api.auth.agent_principal import (
    AgentApiError,
    AgentPrincipal,
    require_agent_principal,
    require_publisher_principal,
)
from admin_api.db.deps import get_db_session
from admin_api.services.access_requests import (
    AccessRequestError,
    cancel_access_request,
    check_decision_ttl,
    create_access_request,
    decide_access_request,
    list_access_requests,
)
from admin_api.services.agent_grants import (
    GRANT_ACTION_PATTERN,
    decode_wire_id,
)
from admin_api.services.agent_publishing import parse_agent_body, validation_body
from admin_api.services.grants import Grantor
from mintkey_models.tenant_ctx import set_tenant_context

router = APIRouter()

_SERVICE_REF_PATTERN: Final = re.compile(r"^[A-Za-z0-9_.-]{1,128}$")
_ACTION_PATTERN: Final = re.compile(GRANT_ACTION_PATTERN)

_STATUSES: Final = frozenset(
    {"pending", "approved", "denied", "cancelled", "expired"}
)

_MIN_TTL_SECONDS: Final = 60
_MAX_TTL_SECONDS: Final = 7_776_000
_MAX_TEXT = 500

_INVALID_ID_TITLE: Final = "Invalid id"


def _invalid_id(field: str) -> AgentApiError:
    """The 422 body of an id that does not decode."""
    return AgentApiError(
        422,
        {"code": "mintkey:invalid_id", "title": _INVALID_ID_TITLE, "field": field},
    )


def _agent_error(exc: AccessRequestError) -> AgentApiError:
    """Re-key a rule refusal in the agent error convention (design D5)."""
    body: dict[str, Any] = {
        "code": f"mintkey:{exc.code}",
        "title": exc.title,
        **exc.detail,
    }
    return AgentApiError(exc.status_code, body)


def _check_service_ref(value: object, field: str = "service_id") -> str:
    """Refuse a service reference that is not a slug or a decodable ``svc_`` id."""
    if (
        not isinstance(value, str)
        or _SERVICE_REF_PATTERN.fullmatch(value) is None
        or (value and set(value) == {"."})
    ):
        raise AgentApiError(422, validation_body(field))
    if value.startswith("svc_") and decode_wire_id(value, "svc") is None:
        raise _invalid_id(field)
    return value


def _check_status(value: object, field: str = "status") -> str | None:
    """Check a status filter: ``all`` means no filter, else one of the five."""
    if value is None:
        return None
    if isinstance(value, str) and value in _STATUSES:
        return value
    if value == "all":
        return None
    raise AgentApiError(422, validation_body(field))


_T = TypeVar("_T")


async def _audit_rule(
    rule: Callable[..., Awaitable[_T]], *args: Any, **kwargs: Any
) -> _T:
    """Run a rule of ``admin_api.services.access_requests``.

    Every state-changing rule writes its own ``access_request.*`` event (D1),
    so a handler that reaches this helper is an audited write handler.
    """
    return await rule(*args, **kwargs)


class AgentAccessRequestCreate(BaseModel):
    """The create body: the declared fields only, extra keys refused."""

    model_config = ConfigDict(extra="forbid")

    service_id: str
    ttl_seconds: StrictInt
    action: str = "call"
    reason: str | None = None

    @field_validator("service_id")
    @classmethod
    def _validate_service_id(cls, value: str) -> str:
        if (
            _SERVICE_REF_PATTERN.fullmatch(value) is None
            or (value and set(value) == {"."})
        ):
            raise ValueError("service_id does not match the required pattern")
        return value

    @field_validator("ttl_seconds")
    @classmethod
    def _validate_ttl(cls, value: int) -> int:
        if not _MIN_TTL_SECONDS <= value <= _MAX_TTL_SECONDS:
            raise ValueError("ttl_seconds is out of range")
        return value

    @field_validator("action")
    @classmethod
    def _validate_action(cls, value: str) -> str:
        if _ACTION_PATTERN.fullmatch(value) is None:
            raise ValueError("action does not match the required pattern")
        return value

    @field_validator("reason")
    @classmethod
    def _validate_reason(cls, value: str | None) -> str | None:
        if value is not None and len(value) > _MAX_TEXT:
            raise ValueError("reason is too long")
        return value


class AgentAccessRequestDecision(BaseModel):
    """The decision body: ``ttl_seconds`` stays untyped for ``check_decision_ttl``."""

    model_config = ConfigDict(extra="forbid")

    decision: str
    ttl_seconds: object = None
    note: str | None = None

    @field_validator("decision")
    @classmethod
    def _validate_decision(cls, value: str) -> str:
        if value not in ("approve", "deny"):
            raise ValueError("decision must be approve or deny")
        return value

    @field_validator("note")
    @classmethod
    def _validate_note(cls, value: str | None) -> str | None:
        if value is not None and len(value) > _MAX_TEXT:
            raise ValueError("note is too long")
        return value


@router.post("/access-requests")
async def create_agent_access_request(
    request: Request,
    principal: AgentPrincipal = Depends(require_agent_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Ask for time-boxed access to a service of the caller's tenant (201)."""
    body = await parse_agent_body(request, AgentAccessRequestCreate)
    _check_service_ref(body.service_id)

    await set_tenant_context(session, principal.tenant_id)
    try:
        view = await _audit_rule(
            create_access_request,
            session,
            tenant_id=principal.tenant_id,
            requester_agent_id=str(principal.agent_id),
            service_ref=body.service_id,
            action=body.action,
            ttl_seconds=body.ttl_seconds,
            reason=body.reason,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        raise _agent_error(exc) from exc
    return JSONResponse(status_code=201, content=view)


@router.get("/access-requests")
async def list_my_access_requests(
    request: Request,
    principal: AgentPrincipal = Depends(require_agent_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """List the caller's own requests, optionally filtered by status (200)."""
    status = _check_status(request.query_params.get("status"))

    await set_tenant_context(session, principal.tenant_id)
    try:
        views = await list_access_requests(
            session,
            tenant_id=principal.tenant_id,
            now=datetime.now(timezone.utc),
            requester_agent_id=str(principal.agent_id),
            status=status,
        )
    except AccessRequestError as exc:
        raise _agent_error(exc) from exc
    return JSONResponse(status_code=200, content={"access_requests": views})


@router.post("/access-requests/{request_id}/cancel")
async def cancel_my_access_request(
    request_id: str,
    principal: AgentPrincipal = Depends(require_agent_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Cancel the caller's own pending request (200)."""
    db_id = decode_wire_id(request_id, "areq")
    if db_id is None:
        raise _invalid_id("request_id")

    await set_tenant_context(session, principal.tenant_id)
    try:
        view = await _audit_rule(
            cancel_access_request,
            session,
            tenant_id=principal.tenant_id,
            requester_agent_id=str(principal.agent_id),
            request_id=db_id,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        raise _agent_error(exc) from exc
    return JSONResponse(status_code=200, content=view)


@router.get("/incoming-access-requests")
async def list_incoming_access_requests(
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """List the requests for the services the caller owns (200)."""
    raw_status = request.query_params.get("status", "pending")
    status = _check_status(raw_status)
    service_ref = request.query_params.get("service_id")
    if service_ref is not None:
        _check_service_ref(service_ref)

    await set_tenant_context(session, principal.tenant_id)
    try:
        views = await list_access_requests(
            session,
            tenant_id=principal.tenant_id,
            now=datetime.now(timezone.utc),
            owner_agent_id=str(principal.agent_id),
            service_ref=service_ref,
            status=status,
        )
    except AccessRequestError as exc:
        raise _agent_error(exc) from exc
    return JSONResponse(status_code=200, content={"access_requests": views})


@router.post("/incoming-access-requests/{request_id}/decision")
async def decide_incoming_access_request(
    request_id: str,
    request: Request,
    principal: AgentPrincipal = Depends(require_publisher_principal),
    session: AsyncSession = Depends(get_db_session, scope="function"),
) -> JSONResponse:
    """Approve or deny a request for a service the caller owns (200)."""
    body = await parse_agent_body(request, AgentAccessRequestDecision)
    if "ttl_seconds" in body.model_fields_set and body.decision != "approve":
        raise AgentApiError(422, validation_body("ttl_seconds"))

    db_id = decode_wire_id(request_id, "areq")
    if db_id is None:
        raise _invalid_id("request_id")

    if body.decision == "approve" and "ttl_seconds" in body.model_fields_set:
        try:
            ttl_seconds = check_decision_ttl(body.ttl_seconds)
        except AccessRequestError as exc:
            raise _agent_error(exc) from exc
    else:
        ttl_seconds = None

    await set_tenant_context(session, principal.tenant_id)
    try:
        view = await _audit_rule(
            decide_access_request,
            session,
            tenant_id=principal.tenant_id,
            request_id=db_id,
            decision=body.decision,
            decider=Grantor("agent", str(principal.agent_id)),
            ttl_seconds=ttl_seconds,
            note=body.note,
            now=datetime.now(timezone.utc),
        )
    except AccessRequestError as exc:
        raise _agent_error(exc) from exc
    return JSONResponse(status_code=200, content=view)
