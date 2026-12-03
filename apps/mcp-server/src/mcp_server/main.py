"""
MCP Server FastAPI application factory.

Agents authenticate with Agent API keys validated against admin-api's
/v1/internal/validate-agent-key endpoint.

Source: ADR-0009; Req 6.
"""
from __future__ import annotations

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from mcp_server.auth.agent_key import agent_key_from_request, validate_agent_key
from mcp_server.tools.access_grants import router as access_grants_router
from mcp_server.tools.access_requests import router as access_requests_router
from mcp_server.tools.bootstrap import router as bootstrap_router
from mcp_server.tools.discovery import router as discovery_router
from mcp_server.tools.email_delete_email import router as email_delete_email_router
from mcp_server.tools.email_download_attachment import router as email_download_attachment_router
from mcp_server.tools.email_fetch_message import router as email_fetch_message_router
from mcp_server.tools.email_list_emails import router as email_list_emails_router
from mcp_server.tools.email_list_mailboxes import router as email_list_mailboxes_router
from mcp_server.tools.email_mark_email import router as email_mark_email_router
from mcp_server.tools.email_move_email import router as email_move_email_router
from mcp_server.tools.email_search_messages import router as email_search_messages_router
from mcp_server.tools.email_send import router as email_send_router
from mcp_server.tools.jsonrpc import router as jsonrpc_router
from mcp_server.tools.landing import router as landing_router
from mcp_server.tools.request_token import router as request_token_router
from mcp_server.tools.secret_delete import router as secret_delete_router
from mcp_server.tools.secret_get import router as secret_get_router
from mcp_server.tools.secret_list import router as secret_list_router
from mcp_server.tools.secret_put import router as secret_put_router
from mcp_server.tools.service_publishing import router as service_publishing_router

# ---------------------------------------------------------------------------
# Prometheus metrics — T-1.10.2
# ---------------------------------------------------------------------------
try:
    from prometheus_client import (
        Counter,
        Histogram,
        CONTENT_TYPE_LATEST,
        generate_latest,
        REGISTRY,
    )

    try:
        _REQUESTS_TOTAL = Counter(
            "mintkey_requests_total",
            "Total HTTP requests processed by mcp-server",
            ["method", "path", "status"],
        )
    except ValueError:
        _REQUESTS_TOTAL = REGISTRY._names_to_collectors.get("mintkey_requests_total")
    try:
        _REQUEST_DURATION = Histogram(
            "mintkey_request_duration_seconds",
            "HTTP request duration in seconds",
            ["method", "path"],
        )
    except ValueError:
        _REQUEST_DURATION = REGISTRY._names_to_collectors.get("mintkey_request_duration_seconds")
    _PROMETHEUS_AVAILABLE = True
except ImportError:
    _PROMETHEUS_AVAILABLE = False


def create_app() -> FastAPI:
    app = FastAPI(title="Mintkey MCP Server", version="0.1.0-experimental")

    # Wire OTel OTLP exporter — gracefully skipped when the SDK/exporter packages
    # are not installed (e.g. in the host test environment).
    try:
        from mcp_server.middleware.otel import configure_otel
        configure_otel(app)
    except Exception:  # noqa: BLE001
        pass

    @app.middleware("http")
    async def agent_key_middleware(request: Request, call_next):
        # Health check, metrics, instructions, and bootstrap bypass auth.
        # /v1/tools/bootstrap is intentionally unauthenticated — it is the
        # pre-auth entry point that teaches agents how to authenticate (R6).
        if request.url.path in (
            "/health", "/v1/health", "/metrics",
            "/v1/tools/instructions", "/v1/tools/bootstrap",
            # MCP-D-A landing pages — structural metadata only, no tenant data
            "/", "/v1", "/mcp", "/v1/mcp", "/v1/tools",
        ):
            return await call_next(request)

        # Accept both Authorization: Bearer <key> and X-API-Key: <key>
        token = agent_key_from_request(request)
        if token is not None:
            ctx, err = await validate_agent_key(token)
            if ctx is not None:
                request.state.agent_context = ctx
            elif err == "service_unavailable":
                # The key was never judged (timeout / connection error / 5xx).
                # Answer 503 with Retry-After; do not run the route. The body is
                # a constant so it says nothing about the key.
                return JSONResponse(
                    status_code=503,
                    content={"code": "mintkey:auth_unavailable"},
                    headers={"Retry-After": "1"},
                )
        return await call_next(request)

    @app.get("/health")
    async def health():
        return JSONResponse({"status": "ok"})

    @app.get("/metrics")
    async def metrics():
        """Prometheus metrics endpoint — T-1.10.2."""
        if not _PROMETHEUS_AVAILABLE:
            return Response("# prometheus-client not installed\n", media_type="text/plain")
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    # landing router first — unauthenticated GET discovery pages (MCP-D-A)
    app.include_router(landing_router)
    # JSON-RPC dispatcher — POST /, /mcp, /v1/mcp (MCP-D-BE)
    # Must come AFTER landing_router so GET on those paths still hits landing.py.
    # /, /mcp, /v1/mcp remain in the auth bypass list because method-level auth
    # is enforced inside the dispatcher for tools/* methods.
    app.include_router(jsonrpc_router)
    # bootstrap router next — it has no auth; registers GET /v1/tools/bootstrap (R6)
    app.include_router(bootstrap_router)
    app.include_router(discovery_router)
    app.include_router(request_token_router)
    # Email tools (feat/agent-email-e2e + feat/email-tools-list-attach-move-mark-delete)
    app.include_router(email_list_mailboxes_router)
    app.include_router(email_fetch_message_router)
    app.include_router(email_search_messages_router)
    app.include_router(email_send_router)
    # 5 new tools implemented in feat/email-tools-list-attach-move-mark-delete
    app.include_router(email_list_emails_router)
    app.include_router(email_download_attachment_router)
    app.include_router(email_move_email_router)
    app.include_router(email_mark_email_router)
    app.include_router(email_delete_email_router)
    # Agent secret tools (ADR-0025)
    app.include_router(secret_put_router)
    app.include_router(secret_get_router)
    app.include_router(secret_list_router)
    app.include_router(secret_delete_router)
    # Publisher service tools (agent-service-tools)
    app.include_router(service_publishing_router)
    # Publisher grant tools (agent-granted-access)
    app.include_router(access_grants_router)
    # Access-request tools (agent-access-requests)
    app.include_router(access_requests_router)
    return app


app = create_app()
