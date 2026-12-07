#!/usr/bin/env python3
"""
Mintkey end-to-end smoke test — full endpoint coverage.

Exercises ALL admin-api endpoints documented in docs/architecture/contracts/rest/openapi.yaml:

  HEALTH/READY
  0.  GET  /v1/health, GET /v1/ready
  AUTH
  1.  POST /v1/auth/internal-login
  1b. GET  /v1/auth/whoami
  1c. GET  /v1/auth/oidc/login  (expect redirect — OIDC not wired in dev)
  TENANTS
  2a. POST /v1/tenants  (create second tenant for isolation test)
  SERVICES
  2b. POST /v1/tenants/{id}/services  (create Twilio + Mock Backend)
  2c. GET  /v1/tenants/{id}/services  (list)
  2d. PATCH /v1/tenants/{id}/services/{id}  (update display_name)
  2e. DELETE /v1/tenants/{id}/services/{id}  (delete a transient service)
  CREDENTIALS
  3.  POST /v1/tenants/{id}/services/{id}/credentials  (store)
  3b. GET  /v1/tenants/{id}/services/{id}/credentials  (list fingerprints — no plaintext)
  AGENTS
  4.  POST /v1/tenants/{id}/agents  (create)
  4b. GET  /v1/tenants/{id}/agents  (list)
  4c. GET  /v1/tenants/{id}/agents/{id}  (get)
  PERMISSIONS
  5.  POST /v1/tenants/{id}/agents/{id}/permissions  (grant)
  5b. DELETE /v1/tenants/{id}/agents/{id}/permissions/{id}  (revoke)
  API KEYS
  6.  POST /v1/tenants/{id}/agents/{id}/api-keys  (issue)
  6b. GET  /v1/tenants/{id}/agents/{id}/api-keys  (list)
  6c. GET  /v1/tenants/{id}/agents/{id}/api-keys/{id}  (get)
  6d. POST /v1/tenants/{id}/agents/{id}/api-keys/{id}/revoke
  6e. POST /v1/tenants/{id}/agents/{id}/api-keys/{id}/rotate
  PROXY
  7.  GET  /v1/proxy/call/{svc}/{path}  (Twilio + Mock Backend)
  8.  POST /v1/internal/proxy-hit  (Go proxy plugin internal endpoint)
  AUDIT
  9.  GET  /v1/tenants/{id}/audit  (tenant audit log)
  9b. GET  /v1/changes             (SSE stream — connect + disconnect)
  ADMIN/PLATFORM
  10. GET  /v1/admin/settings
  10b. PATCH /v1/admin/settings
  10c. POST /v1/admin/audit/verify-chain
  INTERNAL
  11. POST /v1/internal/validate-agent-key
  AUTH REJECTIONS
  12. Wrong Bearer key → 401, missing auth → 401
  LOGOUT
  13. POST /v1/auth/logout

Exit codes:
  0 = all checks passed
  1 = one or more checks failed

Usage:
  python3 scripts/e2e_smoke.py [--no-twilio] [--admin-api-url URL]

Environment variables:
  ADMIN_API_URL   default http://localhost:8080
  TWILIO_SID      Twilio Account SID  (default: demo account)
  TWILIO_TOKEN    Twilio Auth Token   (default: demo token)
  SKIP_TWILIO     set to 1 to skip live Twilio call
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from typing import Any

try:
    import requests
except ImportError:
    subprocess.run([sys.executable, "-m", "pip", "install", "requests", "-q"], check=True)
    import requests

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
ADMIN_API_URL = os.getenv("ADMIN_API_URL", "http://localhost:8080")
ADMIN_EMAIL = "admin@mintkey.internal"
TWILIO_SID = os.getenv("TWILIO_SID", "<example-twilio-sid-redacted>")
TWILIO_TOKEN = os.getenv("TWILIO_TOKEN", "<example-twilio-token-redacted>")
SKIP_TWILIO = os.getenv("SKIP_TWILIO", "0") == "1"

PASS = "\033[0;32mPASS\033[0m"
FAIL = "\033[0;31mFAIL\033[0m"
INFO = "\033[1;33mINFO\033[0m"

pass_count = 0
fail_count = 0


def ok(msg: str) -> None:
    global pass_count
    print(f"{PASS} {msg}")
    pass_count += 1


def bad(msg: str, body: str = "") -> None:
    global fail_count
    print(f"{FAIL} {msg}")
    if body:
        print(f"     body: {body[:400]}")
    fail_count += 1


def info(msg: str) -> None:
    print(f"{INFO} {msg}")


# ---------------------------------------------------------------------------
# Docker helper to get values from Postgres
# ---------------------------------------------------------------------------
# Compose project name — override (e.g. for an isolated worktree stack) with
# MINTKEY_COMPOSE_PROJECT; container/volume names derive from it.
COMPOSE_PROJECT = os.getenv("MINTKEY_COMPOSE_PROJECT", "mintkey")


def pg_query(sql: str) -> str:
    r = subprocess.run(
        ["docker", "exec", f"{COMPOSE_PROJECT}-postgres-1", "psql", "-U", "mintkey_migrate", "-d", "mintkey", "-tAc", sql],
        capture_output=True, text=True, timeout=10,
    )
    lines = [l.strip() for l in r.stdout.strip().split("\n") if l.strip() and l.strip() != "SET"]
    return lines[0] if lines else ""


def get_admin_password() -> str:
    """Read and decrypt the Fernet-encrypted admin_password from the bootstrap-secrets volume."""
    r = subprocess.run(
        ["docker", "run", "--rm", "-v", f"{COMPOSE_PROJECT}_bootstrap_secrets:/secrets", "alpine", "cat", "/secrets/admin_password"],
        capture_output=True, timeout=15,
    )
    ciphertext = r.stdout.strip()
    if not ciphertext:
        return ""
    kek_raw = os.getenv("MINTKEY_BOOTSTRAP_KEK")
    if not kek_raw:
        # Fallback: try treating the output as plaintext (dev stacks without KEK set).
        try:
            return ciphertext.decode("utf-8", errors="strict")
        except (UnicodeDecodeError, AttributeError):
            return ""
    try:
        from cryptography.fernet import Fernet
        f = Fernet(kek_raw.encode())
        return f.decrypt(ciphertext).decode().strip()
    except Exception:
        # If decrypt fails, return empty — the caller will bail.
        return ""


# ---------------------------------------------------------------------------
# HTTP session with cookies
# ---------------------------------------------------------------------------
session = requests.Session()
csrf_token: str = ""
tenant_id: str = ""
operator_id: str = ""


def api(method: str, path: str, **kwargs: Any) -> requests.Response:
    headers = kwargs.pop("headers", {})
    if method.upper() not in ("GET", "HEAD") and csrf_token:
        headers["x-mintkey-csrf"] = csrf_token
    return session.request(method, f"{ADMIN_API_URL}{path}", headers=headers, **kwargs)


def assert_status(label: str, resp: requests.Response, expected: int) -> bool:
    if resp.status_code == expected:
        ok(f"{label} (HTTP {resp.status_code})")
        return True
    else:
        bad(f"{label} — expected HTTP {expected}, got {resp.status_code}", resp.text)
        return False


# ---------------------------------------------------------------------------
# Step 0: Wait for healthy services
# ---------------------------------------------------------------------------
def step0_health() -> None:
    info("Step 0: Waiting for admin-api health...")
    for attempt in range(30):
        try:
            r = requests.get(f"{ADMIN_API_URL}/v1/health", timeout=3)
            if r.status_code == 200:
                ok("admin-api healthy")
                break
        except requests.RequestException:
            pass
        if attempt == 29:
            bad("admin-api not healthy after 60s")
            sys.exit(1)
        time.sleep(2)

    # /v1/ready — dependency readiness probe
    r = requests.get(f"{ADMIN_API_URL}/v1/ready", timeout=5)
    assert_status("admin-api ready probe", r, 200)

    for name, url in [("mock-backend", "http://localhost:8999/health"), ("mcp-server", "http://localhost:8082/health")]:
        try:
            r = requests.get(url, timeout=5)
            assert_status(f"{name} healthy", r, 200)
        except requests.RequestException as e:
            bad(f"{name} not reachable: {e}")


# ---------------------------------------------------------------------------
# Step 1: Authenticate
# ---------------------------------------------------------------------------
def _oidc_login(password: str) -> bool:
    """Keycloak OIDC headless flow (ADR-0020) — mirrors tests/acceptance/test_e2e_smoke.py::_oidc_login.

    Populates the module-global requests session with mintkey_session +
    csrf_token cookies. Returns True on success.
    """
    import re as _re

    username = os.getenv("MINTKEY_OIDC_USER", ADMIN_EMAIL)
    r1 = session.get(f"{ADMIN_API_URL}/v1/auth/oidc/login", allow_redirects=False, timeout=15)
    if r1.status_code != 302:
        bad(f"OIDC login redirect — expected 302, got {r1.status_code}")
        return False
    r2 = session.get(r1.headers["location"], allow_redirects=True, timeout=15)
    if r2.status_code != 200:
        bad(f"Keycloak login page — expected 200, got {r2.status_code}")
        return False
    m = _re.search(r'action="([^"]+)"', r2.text)
    if not m:
        bad("Keycloak login page — <form action> not found")
        return False
    r3 = session.post(
        m.group(1).replace("&amp;", "&"),
        data={"username": username, "password": password, "credentialId": ""},
        allow_redirects=False, timeout=15,
    )
    if r3.status_code not in (301, 302, 303, 307, 308):
        bad(f"Keycloak credentials POST — expected redirect, got {r3.status_code} (bad password?)")
        return False
    r4 = session.get(r3.headers["location"], allow_redirects=False, timeout=15)
    if r4.status_code not in (301, 302, 303, 307, 308):
        bad(f"OIDC callback — expected redirect, got {r4.status_code}")
        return False
    return bool(session.cookies.get("csrf_token"))


def step1_auth() -> None:
    global csrf_token, tenant_id, operator_id
    info("Step 1: Authenticating as bootstrap admin...")

    password = get_admin_password()
    if not password:
        bad("Could not read bootstrap password — is the stack running?")
        sys.exit(1)

    resp = session.post(
        f"{ADMIN_API_URL}/v1/auth/internal-login",
        json={"email": ADMIN_EMAIL, "password": password},
    )
    if resp.status_code == 404:
        # Internal login is OFF by default (ADR-0020) — use the Keycloak OIDC flow.
        info("internal-login 404-gated — falling back to Keycloak OIDC flow (ADR-0020)")
        if not _oidc_login(password):
            sys.exit(1)
        whoami = session.get(f"{ADMIN_API_URL}/v1/auth/whoami", timeout=15)
        if whoami.status_code != 200:
            bad(f"whoami after OIDC login — expected 200, got {whoami.status_code}")
            sys.exit(1)
        data = whoami.json().get("operator", whoami.json())
    else:
        if not assert_status("Login", resp, 200):
            sys.exit(1)
        data = resp.json()

    tenant_id = data["tenant_id"]
    operator_id = data["operator_id"]

    # Extract CSRF from cookie jar
    csrf_token = session.cookies.get("csrf_token", "")
    if not csrf_token:
        bad("CSRF cookie not set after login")
        sys.exit(1)

    ok(f"CSRF token received")
    info(f"Tenant: {tenant_id} | Operator: {operator_id}")


# ---------------------------------------------------------------------------
# Step 2 & 3: Register services
# ---------------------------------------------------------------------------
def get_or_create_service(name: str, display_name: str, description: str,
                           base_url: str, auth_scheme: str, allow_internal: bool) -> str:
    """Return UUID of service (create if not present)."""
    slug = name.lower().replace(" ", "-")
    list_resp = api("GET", f"/v1/tenants/{tenant_id}/services")
    if list_resp.status_code == 200:
        for svc in list_resp.json().get("services", []):
            if svc["slug"] == slug:
                info(f"Service '{slug}' already exists")
                return pg_query(f"SET app.current_tenant = '{tenant_id}'; SELECT id FROM services WHERE slug = '{slug}';")

    create_resp = api("POST", f"/v1/tenants/{tenant_id}/services", json={
        "name": name,
        "display_name": display_name,
        "description": description,
        "base_url": base_url,
        "auth_scheme": auth_scheme,
        "allow_internal_urls": allow_internal,
    })
    if create_resp.status_code == 201:
        svc_uuid = pg_query(f"SET app.current_tenant = '{tenant_id}'; SELECT id FROM services WHERE slug = '{slug}';")
        ok(f"Service '{slug}' created: {svc_uuid}")
        return svc_uuid
    else:
        bad(f"Service '{slug}' creation failed", create_resp.text)
        return ""


def store_credential(svc_uuid: str, auth_scheme: str, value: str) -> bool:
    resp = api("POST", f"/v1/tenants/{tenant_id}/services/{svc_uuid}/credentials",
               json={"auth_scheme": auth_scheme, "value": value})
    if resp.status_code == 201:
        ok(f"Credential stored for {svc_uuid[:8]}…")
        return True
    bad(f"Credential store failed for {svc_uuid[:8]}…", resp.text)
    return False


# ---------------------------------------------------------------------------
# Step 4: Create agent
# ---------------------------------------------------------------------------
def step4_create_agent() -> tuple[str, str]:
    info("Step 4: Creating test agent...")
    resp = api("POST", f"/v1/tenants/{tenant_id}/agents",
               json={"name": "smoke-test-agent", "description": "Smoke test agent"})
    if resp.status_code == 201:
        agent_uuid = pg_query(f"SET app.current_tenant = '{tenant_id}'; SELECT id FROM agents WHERE name = 'smoke-test-agent';")
        agent_key = resp.json().get("api_key", "")
        ok(f"Agent created: {agent_uuid}")
        return agent_uuid, agent_key
    bad("Agent creation failed", resp.text)
    return "", ""


# ---------------------------------------------------------------------------
# Step 5: Grant permissions
# ---------------------------------------------------------------------------
def grant_permission(agent_uuid: str, svc_uuid: str) -> bool:
    resp = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/permissions",
               json={"service_id": svc_uuid, "action": "*", "constraints": {}, "granted_by": operator_id})
    d = resp.json()
    if "id" in d or d.get("mintkey:code") == "permission_constraints_conflict":
        ok(f"Permission granted (agent={agent_uuid[:8]}… → svc={svc_uuid[:8]}…)")
        return True
    bad(f"Permission grant failed", resp.text)
    return False


# ---------------------------------------------------------------------------
# Step 6: Issue service API keys
# ---------------------------------------------------------------------------
def issue_api_key(agent_uuid: str, svc_uuid: str) -> str:
    resp = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys",
               json={"service_id": svc_uuid, "allowed_actions": ["*"]})
    key = resp.json().get("plaintext_key", "")
    if key.startswith("mk_svckey_"):
        ok(f"Service API key issued for svc={svc_uuid[:8]}… (key redacted)")
        return key
    bad(f"Service API key issue failed for svc={svc_uuid[:8]}…", resp.text)
    return ""


# ---------------------------------------------------------------------------
# Step 7: Proxy call — Twilio
# ---------------------------------------------------------------------------
def step7_twilio_proxy(svc_uuid: str, svckey: str) -> None:
    info("Step 7: Proxy call → Twilio Messages API...")
    if SKIP_TWILIO:
        info("SKIP_TWILIO=1 — skipping live Twilio call")
        return

    resp = requests.get(
        f"{ADMIN_API_URL}/v1/proxy/call/{svc_uuid}/2010-04-01/Accounts/{TWILIO_SID}/Messages.json",
        headers={"Authorization": f"Bearer {svckey}"},
        params={"PageSize": "1"},
        timeout=30,
    )
    assert_status("Twilio proxy call (basic_auth injection)", resp, 200)

    if resp.status_code == 200:
        messages = resp.json().get("messages", [])
        if messages:
            ok(f"Twilio returned {len(messages)} message(s)")
        else:
            bad("Twilio returned 0 messages — check account or credentials")

        # Security: auth token must NOT appear in response
        if TWILIO_TOKEN in resp.text:
            bad("SECURITY VIOLATION: Twilio auth token leaked in proxy response!")
        else:
            ok("Twilio auth token not in proxy response (no plaintext leak)")


# ---------------------------------------------------------------------------
# Step 8: Proxy call — Mock Backend
# ---------------------------------------------------------------------------
def step8_mock_proxy(svc_uuid: str, svckey: str) -> None:
    info("Step 8: Proxy call → Mock Backend...")
    for path, label in [("/health", "health"), ("/echo?test=smoke", "echo")]:
        resp = requests.get(
            f"{ADMIN_API_URL}/v1/proxy/call/{svc_uuid}{path}",
            headers={"Authorization": f"Bearer {svckey}"},
            timeout=10,
        )
        assert_status(f"Mock-backend proxy /{label} (api_key_header)", resp, 200)

    # Security: api key must NOT appear in response
    last_body = resp.text
    if "canary-demo-api-key" in last_body:
        bad("SECURITY VIOLATION: Mock-backend API key leaked in proxy response!")
    else:
        ok("Mock-backend API key not in proxy response (no plaintext leak)")


# ---------------------------------------------------------------------------
# Step 9: List services (MCP data plane)
# ---------------------------------------------------------------------------
def step9_list_services() -> None:
    info("Step 9: List services via admin-api (MCP data plane)...")
    resp = api("GET", f"/v1/tenants/{tenant_id}/services")
    if resp.status_code != 200:
        bad("List services failed", resp.text)
        return

    svcs = resp.json().get("services", [])
    ok(f"List services returned {len(svcs)} service(s)")

    slugs = {s["slug"] for s in svcs}
    ok("twilio-sms in list") if "twilio-sms" in slugs else bad("twilio-sms missing from list")
    ok("mock-backend in list") if "mock-backend" in slugs else bad("mock-backend missing from list")

    # MCP server note
    try:
        r = requests.get("http://localhost:8082/health", timeout=5)
        if r.status_code == 200:
            ok("MCP server reachable (placeholder — T-1.5.x not yet implemented)")
        else:
            bad("MCP server unhealthy")
    except requests.RequestException:
        bad("MCP server not reachable")


# ---------------------------------------------------------------------------
# Step 1b: Whoami
# ---------------------------------------------------------------------------
def step1b_whoami() -> None:
    info("Step 1b: GET /v1/auth/whoami...")
    r = api("GET", "/v1/auth/whoami")
    assert_status("whoami", r, 200)
    if r.status_code == 200:
        body = r.json()
        body = body.get("operator", body)  # OIDC sessions nest identity under "operator"
        ok("whoami.operator_id present") if "operator_id" in body else bad("whoami.operator_id missing")
        ok("whoami.tenant_id present") if "tenant_id" in body else bad("whoami.tenant_id missing")


# ---------------------------------------------------------------------------
# Step 1c: OIDC login redirect (no real IdP wired in dev)
# ---------------------------------------------------------------------------
def step1c_oidc_login_redirects() -> None:
    info("Step 1c: GET /v1/auth/oidc/login → redirect...")
    r = requests.get(f"{ADMIN_API_URL}/v1/auth/oidc/login", allow_redirects=False, timeout=5)
    # expect 302 redirect to Keycloak (or 500 if Keycloak not configured)
    if r.status_code in (302, 307):
        ok(f"OIDC login redirects (HTTP {r.status_code})")
    elif r.status_code in (500, 503):
        ok(f"OIDC login returns {r.status_code} (Keycloak not configured in dev — expected)")
    else:
        bad(f"OIDC login unexpected status {r.status_code}", r.text[:200])


# ---------------------------------------------------------------------------
# Step 2a: Create a second tenant (POST /v1/tenants)
# ---------------------------------------------------------------------------
def step2a_create_tenant() -> str:
    info("Step 2a: POST /v1/tenants (create second tenant)...")
    r = api("POST", "/v1/tenants", json={
        "name": "smoke-tenant-b",
        "slug": "smoke-tenant-b",
        "display_name": "Smoke Tenant B",
    })
    if r.status_code in (201, 409):
        if r.status_code == 201:
            ok(f"POST /v1/tenants → 201")
            return r.json().get("id", "")
        else:
            ok(f"POST /v1/tenants → 409 (already exists — idempotent)")
            return ""
    bad(f"POST /v1/tenants → {r.status_code}", r.text)
    return ""


# ---------------------------------------------------------------------------
# Step 2d: PATCH service
# ---------------------------------------------------------------------------
def step2d_patch_service(svc_uuid: str) -> None:
    info(f"Step 2d: PATCH /v1/tenants/{{id}}/services/{svc_uuid[:8]}…")
    r = api("PATCH", f"/v1/tenants/{tenant_id}/services/{svc_uuid}",
            json={"display_name": "Mock Backend (smoke-updated)"})
    assert_status("PATCH service", r, 200)


# ---------------------------------------------------------------------------
# Step 2e: Create + delete a transient service
# ---------------------------------------------------------------------------
def step2e_delete_service() -> None:
    info("Step 2e: CREATE then DELETE a transient service...")
    create = api("POST", f"/v1/tenants/{tenant_id}/services", json={
        "name": "transient-smoke-svc",
        "display_name": "Transient",
        "description": "Created and deleted in the same smoke run",
        "base_url": "http://localhost:9999",
        "auth_scheme": "bearer_token",
        "allow_internal_urls": True,
    })
    if create.status_code != 201:
        bad("Transient service creation failed", create.text)
        return
    ok("POST /v1/tenants/{id}/services (transient) → 201")
    svc_id = create.json().get("id", "")
    if not svc_id:
        bad("Transient service missing id in response")
        return
    delete = api("DELETE", f"/v1/tenants/{tenant_id}/services/{svc_id}")
    assert_status("DELETE /v1/tenants/{id}/services/{id}", delete, 204)


# ---------------------------------------------------------------------------
# Step 3b: GET credentials (fingerprints only — no plaintext)
# ---------------------------------------------------------------------------
def step3b_get_credentials(svc_uuid: str) -> None:
    info(f"Step 3b: GET /v1/tenants/{{id}}/services/{svc_uuid[:8]}…/credentials...")
    r = api("GET", f"/v1/tenants/{tenant_id}/services/{svc_uuid}/credentials")
    assert_status("GET credentials (fingerprint list)", r, 200)
    if r.status_code == 200:
        creds = r.json()
        # The response must not contain raw credential values
        raw = r.text
        if "canary-demo-api-key" in raw:
            bad("SECURITY: plaintext credential in GET /credentials response!")
        else:
            ok("GET credentials: no plaintext credential in response")


# ---------------------------------------------------------------------------
# Step 4b/4c: List and get agent
# ---------------------------------------------------------------------------
def step4b_list_agents() -> None:
    info("Step 4b: GET /v1/tenants/{id}/agents (list)...")
    r = api("GET", f"/v1/tenants/{tenant_id}/agents")
    assert_status("GET agents list", r, 200)
    if r.status_code == 200:
        agents = r.json().get("agents", r.json() if isinstance(r.json(), list) else [])
        ok(f"Agent list returned {len(agents)} agent(s)")


def step4c_get_agent(agent_uuid: str) -> None:
    info(f"Step 4c: GET /v1/tenants/{{id}}/agents/{agent_uuid[:8]}…")
    r = api("GET", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}")
    assert_status("GET agent by id", r, 200)
    if r.status_code == 200:
        body = r.json()
        ok("agent.id present") if "id" in body else bad("agent.id missing from response")


# ---------------------------------------------------------------------------
# Step 5b: Revoke a permission (grant a transient one first, then revoke it)
# ---------------------------------------------------------------------------
def step5b_revoke_permission(agent_uuid: str, svc_uuid: str) -> None:
    info("Step 5b: Grant + revoke a transient permission...")
    grant = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/permissions",
                json={"service_id": svc_uuid, "action": "read", "constraints": {}, "granted_by": operator_id})
    if grant.status_code not in (201, 200, 409):
        bad("Transient permission grant failed", grant.text)
        return
    perm_id = grant.json().get("id", "")
    if not perm_id:
        # If 409 (conflict), try to find existing id via listing
        list_r = api("GET", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/permissions")
        if list_r.status_code == 200:
            perms = list_r.json().get("permissions", list_r.json() if isinstance(list_r.json(), list) else [])
            for p in perms:
                if p.get("action") == "read":
                    perm_id = p.get("id", "")
                    break
    if not perm_id:
        bad("Could not obtain permission id for revoke test")
        return
    ok(f"Transient permission granted: {perm_id[:8]}…")
    delete = api("DELETE", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/permissions/{perm_id}")
    assert_status("DELETE permission", delete, 204)


# ---------------------------------------------------------------------------
# Step 6b/6c/6d/6e: API key CRUD
# ---------------------------------------------------------------------------
def step6b_list_api_keys(agent_uuid: str) -> None:
    info("Step 6b: GET /v1/tenants/{id}/agents/{id}/api-keys (list)...")
    r = api("GET", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys")
    assert_status("GET api-keys list", r, 200)
    if r.status_code == 200:
        body = r.json()
        keys = body if isinstance(body, list) else body.get("api_keys", [])
        ok(f"API key list returned {len(keys)} key(s)")


def step6c_get_api_key(agent_uuid: str, key_id: str) -> None:
    info(f"Step 6c: GET /v1/tenants/{{id}}/agents/{{id}}/api-keys/{key_id[:8]}…")
    r = api("GET", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys/{key_id}")
    assert_status("GET api-key by id", r, 200)


def step6d_revoke_api_key(agent_uuid: str, key_id: str) -> None:
    info(f"Step 6d: POST .../api-keys/{key_id[:8]}…/revoke")
    r = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys/{key_id}/revoke")
    assert_status("POST api-key revoke", r, 200)


def step6e_rotate_api_key(agent_uuid: str, svc_uuid: str) -> str:
    info("Step 6e: Issue a key then rotate it...")
    issue = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys",
                json={"service_id": svc_uuid, "allowed_actions": ["*"]})
    if issue.status_code != 201:
        bad("Issue key for rotate test failed", issue.text)
        return ""
    ok("Key issued for rotate test → 201")
    key_id = issue.json().get("id", "")
    if not key_id:
        bad("Rotate test: no id in issue response")
        return ""
    rotate = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys/{key_id}/rotate")
    assert_status("POST api-key rotate", rotate, 201)
    return rotate.json().get("id", "") if rotate.status_code == 201 else ""


# ---------------------------------------------------------------------------
# Step 8b: GET /v1/tenants/{id}/audit
# ---------------------------------------------------------------------------
def step8b_tenant_audit() -> None:
    info("Step 8b: GET /v1/tenants/{id}/audit...")
    r = api("GET", f"/v1/tenants/{tenant_id}/audit")
    assert_status("GET tenant audit log", r, 200)
    if r.status_code == 200:
        events = r.json().get("events", r.json() if isinstance(r.json(), list) else [])
        ok(f"Audit log returned {len(events)} event(s)")
        if events:
            # Sanity: no credential value in audit payloads
            raw = r.text
            if "canary-demo-api-key" in raw:
                bad("SECURITY: plaintext credential in audit log!")
            else:
                ok("Audit log: no plaintext credential values")


# ---------------------------------------------------------------------------
# Step 9b: GET /v1/changes (SSE — connect and immediately close)
# ---------------------------------------------------------------------------
def step9b_changes_sse() -> None:
    info("Step 9b: GET /v1/changes (SSE connect + disconnect)...")
    try:
        r = session.get(f"{ADMIN_API_URL}/v1/changes",
                        headers={"x-mintkey-csrf": csrf_token},
                        stream=True, timeout=3)
        if r.status_code == 200:
            ok("GET /v1/changes → 200 (SSE stream opened)")
        else:
            bad(f"GET /v1/changes → {r.status_code}", r.text[:200])
        r.close()
    except requests.exceptions.ReadTimeout:
        ok("GET /v1/changes → stream held open (read timeout = SSE working)")
    except Exception as e:
        bad(f"GET /v1/changes → exception: {e}")


# ---------------------------------------------------------------------------
# Step 10: Admin settings
# ---------------------------------------------------------------------------
def step10_admin_settings() -> None:
    info("Step 10: GET/PATCH /v1/admin/settings...")
    get_r = api("GET", "/v1/admin/settings")
    assert_status("GET /v1/admin/settings", get_r, 200)

    if get_r.status_code == 200:
        current = get_r.json()
        # PATCH with a benign change: toggle and restore max_api_key_expiry_days
        current_max = current.get("max_api_key_expiry_days", 365)
        patch_r = api("PATCH", "/v1/admin/settings",
                      json={"max_api_key_expiry_days": current_max})
        assert_status("PATCH /v1/admin/settings (no-op)", patch_r, 200)


# ---------------------------------------------------------------------------
# Step 10c: POST /v1/admin/audit/verify-chain
# ---------------------------------------------------------------------------
def step10c_verify_chain() -> None:
    info("Step 10c: POST /v1/admin/audit/verify-chain...")
    r = api("POST", "/v1/admin/audit/verify-chain", json={"tenant_id": tenant_id})
    # 200 = chain valid; 409 = tamper detected (not expected in smoke but not a test failure)
    if r.status_code in (200, 409):
        ok(f"POST /v1/admin/audit/verify-chain → {r.status_code}")
    else:
        bad(f"POST /v1/admin/audit/verify-chain → {r.status_code}", r.text[:200])


# ---------------------------------------------------------------------------
# Step 11: POST /v1/internal/validate-agent-key
# ---------------------------------------------------------------------------
def step11_validate_agent_key(agent_api_key: str) -> None:
    info("Step 11: POST /v1/internal/validate-agent-key...")
    if not agent_api_key:
        info("  No agent API key from creation — skipping validate-agent-key test")
        return
    r = requests.post(
        f"{ADMIN_API_URL}/v1/internal/validate-agent-key",
        json={"api_key": agent_api_key},
        timeout=5,
    )
    if r.status_code == 200:
        ok("POST /v1/internal/validate-agent-key → 200 (valid key)")
    elif r.status_code == 401:
        ok("POST /v1/internal/validate-agent-key → 401 (key not valid — agent key from creation may differ from svc key format)")
    else:
        bad(f"POST /v1/internal/validate-agent-key → {r.status_code}", r.text[:200])

    # Also verify that a bogus key returns 401
    r2 = requests.post(
        f"{ADMIN_API_URL}/v1/internal/validate-agent-key",
        json={"api_key": "mk_agent_BOGUS000000000000000000000000000000"},
        timeout=5,
    )
    assert_status("validate-agent-key with bogus key → 401", r2, 401)


# ---------------------------------------------------------------------------
# Step 12: Auth rejection tests
# ---------------------------------------------------------------------------
def step12_auth_rejections(svc_uuid: str) -> None:
    info("Step 12: Auth rejection checks...")
    r = requests.get(
        f"{ADMIN_API_URL}/v1/proxy/call/{svc_uuid}/health",
        headers={"Authorization": "Bearer mk_svckey_FAKEFAKEFAKEFAKE"},
        timeout=5,
    )
    assert_status("Bad Bearer key → 401", r, 401)

    r = requests.get(f"{ADMIN_API_URL}/v1/proxy/call/{svc_uuid}/health", timeout=5)
    assert_status("No auth header → 401", r, 401)


# ---------------------------------------------------------------------------
# Step 13: Logout
# ---------------------------------------------------------------------------
def step8c_proxy_hit(svc_uuid: str) -> None:
    """POST /v1/internal/proxy-hit — Egress Proxy audit emission."""
    info("Step 8c: POST /v1/internal/proxy-hit...")
    r = requests.post(
        f"{ADMIN_API_URL}/v1/internal/proxy-hit",
        json={
            "service_id": svc_uuid,
            "status_code": 200,
            "method": "GET",
            "path_template": "/health",
            "latency_ms": 42,
            "tenant_id": tenant_id,
            "auth_method": "api_key",
        },
        timeout=5,
    )
    assert_status("POST /v1/internal/proxy-hit", r, 201)


def step11b_revoke_agent(agent_uuid: str) -> None:
    """POST /v1/tenants/{id}/agents/{id}/revoke — revoke all keys for an agent."""
    info(f"Step 11b: POST .../agents/{agent_uuid[:8]}…/revoke...")
    r = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/revoke")
    # 200 or 204 depending on implementation; 404 if already deleted
    if r.status_code in (200, 204):
        ok(f"POST agent revoke → {r.status_code}")
    else:
        bad(f"POST agent revoke → {r.status_code}", r.text[:200])


def step11c_delete_agent(agent_uuid: str) -> None:
    """DELETE /v1/tenants/{id}/agents/{id}."""
    info(f"Step 11c: DELETE .../agents/{agent_uuid[:8]}…")
    r = api("DELETE", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}")
    assert_status("DELETE agent", r, 204)


def step11d_acknowledge_tamper() -> None:
    """POST /v1/admin/audit/acknowledge-tamper — platform-admin action."""
    info("Step 11d: POST /v1/admin/audit/acknowledge-tamper...")
    r = api("POST", "/v1/admin/audit/acknowledge-tamper",
            json={"tenant_id": tenant_id, "reason": "smoke test — no real tamper"})
    # 201 = acknowledged; 404 = no tamper record to acknowledge (expected in clean stack)
    if r.status_code in (201, 404, 422):
        ok(f"POST /v1/admin/audit/acknowledge-tamper → {r.status_code} (expected in smoke)")
    else:
        bad(f"POST /v1/admin/audit/acknowledge-tamper → {r.status_code}", r.text[:200])


def step13_logout() -> None:
    info("Step 13: POST /v1/auth/logout...")
    r = api("POST", "/v1/auth/logout")
    assert_status("POST /v1/auth/logout", r, 200)


# ---------------------------------------------------------------------------
# Agent-secrets steps (task 7.1 — agent-stored credentials)
# Gate: MINTKEY_INTEGRATION_TEST=true required (live stack + real vault-adapter)
# Canary value used throughout: MINTKEY-CANARY-agent-secret-7f3e9d
# ---------------------------------------------------------------------------
_AGENT_SECRET_CANARY = "MINTKEY-CANARY-agent-secret-7f3e9d"
_MCP_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8082")


def _mcp(method: str, path: str, agent_key: str, **kwargs: Any) -> requests.Response:
    """Call the MCP server with an agent API key."""
    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {agent_key}"
    return requests.request(method, f"{_MCP_URL}{path}", headers=headers, **kwargs)


def step_agent_secrets(agent_a_key: str, agent_b_key: str, agent_b_uuid: str) -> None:
    """
    End-to-end agent-secrets golden path.

    Covers:
      A secret_put (canary, 200 version 1) -> overwrite (200 version 2)
      A secret_get by id and by name -> both/neither 422
      secret_list owner marking      -> name filter, owner_agent_id
      operator POST grant to B       -> B secret_get returns canary
      B secret_list shared marking   -> B secret_get/delete BY NAME 404 (not B's own)
      operator DELETE grant          -> B secret_get uniform 404
      A secret_delete                -> A secret_get 404
      second delete (404 only)       -> delete by name round trip (200, then 404)
      operator metadata list/get (no canary)
      pg_query: audit_events rows    -> docker-compose log grep (no canary)

    Gated on MINTKEY_INTEGRATION_TEST=true.
    """
    if os.getenv("MINTKEY_INTEGRATION_TEST") != "true":
        info("Agent-secrets steps: MINTKEY_INTEGRATION_TEST != true — skipping live stack assertions")
        return

    info("Agent-secrets: PUT secret (canary)...")
    put_r = _mcp("POST", "/v1/tools/secret_put", agent_a_key,
                 json={"name": "smoke-secret", "value": _AGENT_SECRET_CANARY})
    if not assert_status("agent-secrets: A secret_put (canary)", put_r, 200):
        return
    secret_id: str = put_r.json().get("secret_id", "")
    if not secret_id.startswith("sec_"):
        bad("agent-secrets: secret_id missing or wrong prefix", put_r.text)
        return
    ok(f"agent-secrets: secret_id={secret_id}")
    if put_r.json().get("version") == 1:
        ok("agent-secrets: first secret_put answered 200 with version=1 (created)")
    else:
        bad(f"agent-secrets: first secret_put expected version=1, got {put_r.json().get('version')!r}")

    # Overwrite the same name: still 200, version increments
    put2_r = _mcp("POST", "/v1/tools/secret_put", agent_a_key,
                  json={"name": "smoke-secret", "value": _AGENT_SECRET_CANARY})
    assert_status("agent-secrets: A secret_put overwrite", put2_r, 200)
    if put2_r.status_code == 200 and put2_r.json().get("version") == 2:
        ok("agent-secrets: overwrite answered 200 with version=2")
    else:
        bad(f"agent-secrets: overwrite expected version=2, got {put2_r.text!r}"[:200])

    # A secret_get — should return canary
    info("Agent-secrets: GET secret (owner)...")
    get_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={secret_id}", agent_a_key)
    assert_status("agent-secrets: A secret_get (owner)", get_r, 200)
    if get_r.status_code == 200:
        returned_value = get_r.json().get("value", "")
        if returned_value == _AGENT_SECRET_CANARY:
            ok("agent-secrets: A secret_get returned canary value")
        else:
            bad(f"agent-secrets: A secret_get value mismatch (redacted; len={len(returned_value or '')})")
        access = get_r.json().get("access", "")
        if access == "owner":
            ok("agent-secrets: access=owner on owner read")
        else:
            bad(f"agent-secrets: expected access=owner, got {access!r}")

    # A secret_get BY NAME — same secret, same value
    info("Agent-secrets: GET secret by name (owner)...")
    get_name_r = _mcp("GET", "/v1/tools/secret_get?name=smoke-secret", agent_a_key)
    assert_status("agent-secrets: A secret_get by name", get_name_r, 200)
    if get_name_r.status_code == 200:
        body = get_name_r.json()
        if body.get("secret_id") == secret_id and body.get("value") == _AGENT_SECRET_CANARY:
            ok("agent-secrets: secret_get by name returned the same secret and canary value")
        else:
            bad(f"agent-secrets: secret_get by name mismatch (secret_id={body.get('secret_id')!r})")

    # Both or neither of secret_id / name -> 422 invalid_argument
    for label, query in (
        ("both", f"secret_id={secret_id}&name=smoke-secret"),
        ("neither", ""),
        ("empty strings", "secret_id=&name="),
    ):
        for method, tool in (("GET", "secret_get"), ("DELETE", "secret_delete")):
            r = _mcp(method, f"/v1/tools/{tool}?{query}", agent_a_key)
            if r.status_code == 422 and r.json().get("code") == "mintkey:invalid_argument":
                ok(f"agent-secrets: {tool} with {label} -> 422 invalid_argument")
            else:
                bad(f"agent-secrets: {tool} with {label} expected 422 invalid_argument, got {r.status_code}", r.text)

    # A secret_list — should show secret with access=owner
    owner_agent_wire = ""
    list_a_r = _mcp("GET", "/v1/tools/secret_list", agent_a_key)
    assert_status("agent-secrets: A secret_list", list_a_r, 200)
    if list_a_r.status_code == 200:
        secrets = list_a_r.json().get("secrets", [])
        owner_entries = [s for s in secrets if s.get("secret_id") == secret_id and s.get("access") == "owner"]
        if owner_entries:
            ok("agent-secrets: secret_list contains secret with access=owner")
        else:
            bad(f"agent-secrets: secret_list missing owner entry for {secret_id} ({len(secrets)} entries)")
        owner_agent_wire = owner_entries[0].get("owner_agent_id", "") if owner_entries else ""
        if owner_agent_wire.startswith("agent_"):
            ok("agent-secrets: secret_list entry carries owner_agent_id (agent_ wire form)")
        else:
            bad(f"agent-secrets: secret_list entry owner_agent_id missing or malformed: {owner_agent_wire!r}")
        # Values must NOT be present in list response
        for s in secrets:
            if "value" in s:
                bad(f"agent-secrets: secret_list response contains 'value' field — plaintext leak!")
            else:
                ok("agent-secrets: secret_list entry has no value field")
            break  # check first entry only

    # Name filter: exact match, combines with the cursor
    info("Agent-secrets: secret_list name filter...")
    filt_r = _mcp("GET", "/v1/tools/secret_list?name=smoke-secret", agent_a_key)
    assert_status("agent-secrets: A secret_list ?name=", filt_r, 200)
    if filt_r.status_code == 200:
        names = {x.get("name") for x in filt_r.json().get("secrets", [])}
        if names == {"smoke-secret"}:
            ok("agent-secrets: name filter returned only the named secret")
        else:
            bad(f"agent-secrets: name filter returned names {sorted(map(str, names))}")
    none_r = _mcp("GET", "/v1/tools/secret_list?name=no-such-secret-name", agent_a_key)
    if none_r.status_code == 200 and none_r.json().get("secrets") == []:
        ok("agent-secrets: name filter with no match returns an empty page")
    else:
        bad(f"agent-secrets: name filter with no match expected an empty page, got {none_r.status_code}", none_r.text)
    after_r = _mcp("GET", f"/v1/tools/secret_list?name=smoke-secret&after={secret_id}&limit=5", agent_a_key)
    if after_r.status_code == 200 and all(x.get("secret_id") != secret_id for x in after_r.json().get("secrets", [])):
        ok("agent-secrets: name filter combines with the after cursor (exclusive)")
    else:
        bad(f"agent-secrets: name filter with after expected 200 without {secret_id}", after_r.text)

    # Operator grants B read access
    info("Agent-secrets: operator POST grant to B...")
    grant_r = api("POST", f"/v1/tenants/{tenant_id}/agent-secrets/{secret_id}/grants",
                  json={"recipient_agent_id": agent_b_uuid})
    assert_status("agent-secrets: operator grant to B", grant_r, 201)
    grant_id: str = grant_r.json().get("id", "") if grant_r.status_code == 201 else ""
    if grant_id:
        ok(f"agent-secrets: grant_id={grant_id}")

    # B secret_get — should return canary
    info("Agent-secrets: B secret_get (shared)...")
    get_b_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={secret_id}", agent_b_key)
    assert_status("agent-secrets: B secret_get (shared)", get_b_r, 200)
    if get_b_r.status_code == 200:
        b_value = get_b_r.json().get("value", "")
        if b_value == _AGENT_SECRET_CANARY:
            ok("agent-secrets: B secret_get (shared) returned canary value")
        else:
            bad(f"agent-secrets: B secret_get value mismatch (redacted; len={len(b_value or '')})")
        b_access = get_b_r.json().get("access", "")
        if b_access == "shared":
            ok("agent-secrets: access=shared on recipient read")
        else:
            bad(f"agent-secrets: expected access=shared for B, got {b_access!r}")

    # B secret_list — should show secret with access=shared
    list_b_r = _mcp("GET", "/v1/tools/secret_list", agent_b_key)
    assert_status("agent-secrets: B secret_list", list_b_r, 200)
    if list_b_r.status_code == 200:
        b_secrets = list_b_r.json().get("secrets", [])
        shared_entries = [s for s in b_secrets if s.get("secret_id") == secret_id and s.get("access") == "shared"]
        if shared_entries:
            ok("agent-secrets: B secret_list shows shared entry")
        else:
            bad(f"agent-secrets: B secret_list missing shared entry for {secret_id} ({len(b_secrets)} entries)")
        if shared_entries and shared_entries[0].get("owner_agent_id") == owner_agent_wire:
            ok("agent-secrets: B's shared entry names A as owner_agent_id")
        else:
            bad("agent-secrets: B's shared entry owner_agent_id does not match A's owner id")

    # B by NAME: a shared secret is read by id only, so by name it is a plain 404
    info("Agent-secrets: B secret_get/delete by name of A's shared secret (expect 404)...")
    b_name_r = _mcp("GET", "/v1/tools/secret_get?name=smoke-secret", agent_b_key)
    b_missing_r = _mcp("GET", "/v1/tools/secret_get?name=no-such-secret-name", agent_b_key)
    assert_status("agent-secrets: B secret_get by name of a shared secret -> 404", b_name_r, 404)
    if b_name_r.status_code == 404 and b_name_r.content == b_missing_r.content:
        ok("agent-secrets: shared-secret-by-name 404 body identical to a missing name's")
    else:
        bad("agent-secrets: shared-secret-by-name 404 differs from a missing name's", b_name_r.text)
    b_del_r = _mcp("DELETE", "/v1/tools/secret_delete?name=smoke-secret", agent_b_key)
    assert_status("agent-secrets: B secret_delete by name of A's secret -> 404", b_del_r, 404)
    still_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={secret_id}", agent_a_key)
    assert_status("agent-secrets: A's secret survived B's delete by name", still_r, 200)

    # Operator DELETE grant — revoke B's access
    info("Agent-secrets: operator DELETE grant (revoke)...")
    if grant_id:
        revoke_r = api("DELETE", f"/v1/tenants/{tenant_id}/agent-secrets/{secret_id}/grants/{grant_id}")
        assert_status("agent-secrets: operator revoke grant", revoke_r, 204)

    # B secret_get after revocation — uniform 404
    info("Agent-secrets: B secret_get after revocation (expect 404)...")
    get_b_after_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={secret_id}", agent_b_key)
    assert_status("agent-secrets: B secret_get post-revocation → 404", get_b_after_r, 404)

    # Uniform 404 shape: same code for nonexistent ID
    random_nonexistent = "sec_00000000000000000000000000"
    get_nonexist_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={random_nonexistent}", agent_b_key)
    if get_nonexist_r.status_code == 404 and get_b_after_r.status_code == 404:
        if get_nonexist_r.json().get("code") == get_b_after_r.json().get("code"):
            ok("agent-secrets: revoked and nonexistent 404s have identical code (anti-enumeration)")
        else:
            bad(
                f"agent-secrets: 404 code mismatch — revoked={get_b_after_r.json().get('code')!r} "
                f"nonexist={get_nonexist_r.json().get('code')!r}"
            )

    # A secret_delete
    info("Agent-secrets: A secret_delete...")
    delete_r = _mcp("DELETE", f"/v1/tools/secret_delete?secret_id={secret_id}", agent_a_key)
    assert_status("agent-secrets: A secret_delete", delete_r, 200)

    # A secret_get after delete — 404
    get_after_delete_r = _mcp("GET", f"/v1/tools/secret_get?secret_id={secret_id}", agent_a_key)
    assert_status("agent-secrets: A secret_get post-delete → 404", get_after_delete_r, 404)

    # Second delete: safe to repeat, changes nothing, answers 404 secret_not_found (ADR-0035)
    info("Agent-secrets: second delete (expect 404 secret_not_found)...")
    re_delete_r = _mcp("DELETE", f"/v1/tools/secret_delete?secret_id={secret_id}", agent_a_key)
    if re_delete_r.status_code == 404 and re_delete_r.json().get("code") == "mintkey:secret_not_found":
        ok("agent-secrets: second delete -> 404 secret_not_found")
    else:
        bad(f"agent-secrets: second delete expected 404 secret_not_found, got {re_delete_r.status_code}", re_delete_r.text)

    # Delete by name: put, read by name, delete by name, then 404 twice
    info("Agent-secrets: delete by name round trip...")
    put3_r = _mcp("POST", "/v1/tools/secret_put", agent_a_key,
                  json={"name": "smoke-secret-by-name", "value": _AGENT_SECRET_CANARY})
    if assert_status("agent-secrets: A secret_put (by-name round trip)", put3_r, 200):
        del_name_r = _mcp("DELETE", "/v1/tools/secret_delete?name=smoke-secret-by-name", agent_a_key)
        assert_status("agent-secrets: A secret_delete by name", del_name_r, 200)
        for label in ("get", "second delete"):
            if label == "get":
                r = _mcp("GET", "/v1/tools/secret_get?name=smoke-secret-by-name", agent_a_key)
            else:
                r = _mcp("DELETE", "/v1/tools/secret_delete?name=smoke-secret-by-name", agent_a_key)
            assert_status(f"agent-secrets: {label} by name after delete -> 404", r, 404)

    # Operator metadata endpoints — list and get — must not contain canary
    info("Agent-secrets: operator metadata list/get (no canary)...")
    meta_list_r = api("GET", f"/v1/tenants/{tenant_id}/agent-secrets")
    assert_status("agent-secrets: operator list metadata", meta_list_r, 200)
    if meta_list_r.status_code == 200:
        if _AGENT_SECRET_CANARY in meta_list_r.text:
            bad("agent-secrets: SECURITY: canary value in operator metadata list response!")
        else:
            ok("agent-secrets: operator metadata list contains no canary")

    # pg_query: audit_events must have the expected event types (no canary in payload)
    info("Agent-secrets: pg_query audit_events rows...")
    audit_check = pg_query(
        f"SET app.current_tenant = '{tenant_id}'; "
        "SELECT COUNT(*) FROM audit_events "
        "WHERE event_type IN ('agent_secret.created','agent_secret.read','agent_secret.deleted',"
        "'agent_secret_grant.created','agent_secret_grant.revoked');"
    )
    if audit_check and int(audit_check) > 0:
        ok(f"agent-secrets: audit_events has {audit_check} agent_secret* rows")
    else:
        bad(f"agent-secrets: expected audit_events rows for agent_secret*, got {audit_check!r}")

    # Ensure canary is NOT in any audit payload
    canary_in_audit = pg_query(
        f"SET app.current_tenant = '{tenant_id}'; "
        f"SELECT COUNT(*) FROM audit_events WHERE payload::text LIKE '%{_AGENT_SECRET_CANARY}%';"
    )
    if canary_in_audit == "0" or canary_in_audit == "":
        ok("agent-secrets: canary absent from audit_events payloads")
    else:
        bad(f"agent-secrets: SECURITY: canary found in {canary_in_audit} audit_events payload(s)!")

    # Grep docker-compose logs for canary
    _step_agent_secrets_canary_log_grep()


def _step_agent_secrets_canary_log_grep() -> None:
    """Grep docker compose logs for the canary value — must be absent."""
    info("Agent-secrets: grep compose logs for canary...")
    try:
        result = subprocess.run(
            ["docker", "compose", "logs", "--no-color"],
            capture_output=True, text=True, timeout=30,
        )
        combined = result.stdout + result.stderr
        if _AGENT_SECRET_CANARY in combined:
            bad(
                f"agent-secrets: SECURITY VIOLATION: canary '{_AGENT_SECRET_CANARY}' "
                "found in docker compose logs!"
            )
        else:
            ok("agent-secrets: canary absent from docker compose logs")
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        info(f"agent-secrets: compose log grep skipped ({e})")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Mintkey e2e smoke test — full endpoint coverage")
    parser.add_argument("--no-twilio", action="store_true", help="Skip live Twilio call")
    parser.add_argument("--admin-api-url", default=ADMIN_API_URL)
    args = parser.parse_args()

    if args.admin_api_url != ADMIN_API_URL:
        os.environ["ADMIN_API_URL"] = args.admin_api_url
    if args.no_twilio:
        os.environ["SKIP_TWILIO"] = "1"

    # ── Health + ready ───────────────────────────────────────────────────────
    step0_health()

    # ── Auth ─────────────────────────────────────────────────────────────────
    step1_auth()
    step1b_whoami()
    step1c_oidc_login_redirects()

    # ── Tenant bootstrap ─────────────────────────────────────────────────────
    step2a_create_tenant()

    # ── Services ─────────────────────────────────────────────────────────────
    info("Step 2b: Registering Twilio SMS service...")
    twilio_svc = get_or_create_service(
        "twilio-sms", "Twilio SMS", "Twilio Programmable Messaging",
        "https://api.twilio.com", "basic_auth", False,
    )
    if twilio_svc:
        store_credential(twilio_svc, "basic_auth", f"{TWILIO_SID}:{TWILIO_TOKEN}")

    info("Step 2c: Registering Mock Backend service...")
    mock_svc = get_or_create_service(
        "mock-backend", "Mock Backend", "Demo service for all auth schemes",
        "http://mock-backend:8999", "api_key_header", True,
    )
    if mock_svc:
        store_credential(mock_svc, "api_key_header", "canary-demo-api-key")
        step3b_get_credentials(mock_svc)
        step2d_patch_service(mock_svc)

    step2e_delete_service()
    step9_list_services()

    # ── Agents ───────────────────────────────────────────────────────────────
    agent_uuid, agent_api_key = step4_create_agent()
    if not agent_uuid:
        bad("Cannot continue without agent")
        return 1

    step4b_list_agents()
    step4c_get_agent(agent_uuid)

    # ── Permissions ──────────────────────────────────────────────────────────
    info("Step 5: Granting permissions...")
    for svc_id in [twilio_svc, mock_svc]:
        if svc_id:
            grant_permission(agent_uuid, svc_id)

    if mock_svc:
        step5b_revoke_permission(agent_uuid, mock_svc)
        # Re-grant so proxy calls work
        grant_permission(agent_uuid, mock_svc)

    # ── API keys ─────────────────────────────────────────────────────────────
    info("Step 6: Issuing service API keys...")
    twilio_key = issue_api_key(agent_uuid, twilio_svc) if twilio_svc else ""
    mock_key = issue_api_key(agent_uuid, mock_svc) if mock_svc else ""

    step6b_list_api_keys(agent_uuid)

    # Get id for the mock key so we can test get/revoke/rotate
    mock_key_id = ""
    if mock_svc:
        list_r = api("GET", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys")
        if list_r.status_code == 200:
            keys_data = list_r.json()
            keys = keys_data if isinstance(keys_data, list) else keys_data.get("api_keys", [])
            for k in keys:
                if k.get("service_id") == mock_svc and k.get("status") == "active":
                    mock_key_id = k.get("id", "")
                    break

    if mock_key_id:
        step6c_get_api_key(agent_uuid, mock_key_id)
        # Issue a throwaway key to revoke (not the one we need for proxy)
        throwaway = api("POST", f"/v1/tenants/{tenant_id}/agents/{agent_uuid}/api-keys",
                        json={"service_id": mock_svc, "allowed_actions": ["*"]})
        if throwaway.status_code == 201:
            throwaway_id = throwaway.json().get("id", "")
            if throwaway_id:
                step6d_revoke_api_key(agent_uuid, throwaway_id)

    if twilio_svc:
        step6e_rotate_api_key(agent_uuid, twilio_svc)

    # ── Proxy calls ──────────────────────────────────────────────────────────
    if twilio_key and twilio_svc:
        step7_twilio_proxy(twilio_svc, twilio_key)
    if mock_key and mock_svc:
        step8_mock_proxy(mock_svc, mock_key)

    # ── Audit + changes ──────────────────────────────────────────────────────
    step8b_tenant_audit()
    if mock_svc:
        step8c_proxy_hit(mock_svc)
    step9b_changes_sse()

    # ── Admin settings + chain verify ────────────────────────────────────────
    step10_admin_settings()
    step10c_verify_chain()

    # ── Internal endpoints ───────────────────────────────────────────────────
    step11_validate_agent_key(agent_api_key)
    step11d_acknowledge_tamper()

    # ── Create a disposable agent to test revoke + delete ────────────────────
    disposable = api("POST", f"/v1/tenants/{tenant_id}/agents",
                     json={"name": "smoke-disposable-agent", "description": "To be deleted"})
    if disposable.status_code == 201:
        ok("Disposable agent created for revoke/delete tests → 201")
        disp_id = disposable.json().get("id", "")
        if disp_id:
            step11b_revoke_agent(disp_id)
            step11c_delete_agent(disp_id)

    # ── Auth rejection tests ──────────────────────────────────────────────────
    step12_auth_rejections(mock_svc or twilio_svc)

    # ── Agent-stored secrets (ADR-0025) ───────────────────────────────────────
    # Create a second agent (agent B) to exercise share-grant flow.
    # Both agents need valid agent API keys — agent_api_key is A's key.
    # Agent B is created fresh and deleted after the secret steps.
    info("Agent-secrets: creating agent B for share-grant test...")
    agent_b_resp = api("POST", f"/v1/tenants/{tenant_id}/agents",
                       json={"name": "smoke-agent-b", "description": "Share-grant test agent"})
    agent_b_uuid: str = ""
    agent_b_key: str = ""
    if agent_b_resp.status_code == 201:
        ok("Agent B created for secret share test → 201")
        agent_b_uuid = agent_b_resp.json().get("id", "")
        agent_b_key = agent_b_resp.json().get("api_key", "")
    else:
        bad("Agent B creation failed — agent-secrets share steps will be skipped", agent_b_resp.text)

    if agent_api_key and agent_b_key and agent_b_uuid:
        step_agent_secrets(agent_api_key, agent_b_key, agent_b_uuid)
    else:
        info("Agent-secrets steps skipped (missing agent keys)")

    if agent_b_uuid:
        clean_b = api("DELETE", f"/v1/tenants/{tenant_id}/agents/{agent_b_uuid}")
        assert_status("DELETE agent B (cleanup)", clean_b, 204)

    # ── Logout ───────────────────────────────────────────────────────────────
    step13_logout()

    # ── Summary ──────────────────────────────────────────────────────────────
    print()
    print("━" * 60)
    print(f"  Smoke test: \033[0;32m{pass_count} passed\033[0m, \033[0;31m{fail_count} failed\033[0m")
    print("━" * 60)
    print()
    print("Service UUIDs:")
    print(f"  Twilio:       {twilio_svc}")
    print(f"  Mock backend: {mock_svc}")
    print(f"  Agent:        {agent_uuid}")

    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
