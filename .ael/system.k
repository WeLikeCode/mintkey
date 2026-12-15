# Mintkey import boundaries, checked by `ael check` (AEL 0.3.0-rc.1) in the L4 lint gate .l4/gates/lint-ael.sh.
# Phase 1 trial, started 2026-12-15 on the owner's word. Import boundaries only: no symbol or test bindings, so no
# pin file. The gate fails only on a broken boundary (arch/forbidden-dep) and on an uncommitted edit of this folder;
# every other finding is printed as a warning.
#
# Who changes this folder:
# - An L4 unit never does: L4 puts `.ael/**` back after every step (tdd.extra_gate_config_globs).
# - A person, or the owner's delegate, changes it in a commit of its own.
# - Re-pin rule (owner decision 2026-12-15): the delegate may run `ael pin` only in a commit of its own. The message
#   starts "ael pin:", quotes the delta lines `ael pin` printed, and says which answer or task needed it and why the
#   changed test or signature is right. The same text goes on the PR under `ael diff --pr-comment`.
#   `git log --grep '^ael pin:'` lists every re-pin for later review.
#
# A `forbids` rule counts only after a planted import has been shown to fire it: AEL does not report an import it
# cannot resolve. `ael vet` lists a declared `uses` it never sees under "Absences"; that list must stay empty.

import ael
import ael.impl
import ael.ref

ael.Decision("shared_below_apps") {
    title = "Shared packages stay below the apps"
    statement = "packages/go and packages/python are libraries of the apps; they never import an app."
    rationale = "Derived from ADR-0011 (the Go services share one library tree; its layout is now packages/go, not internal/) and ADR-0009 (mintkey-models is the single shared model package of the Admin API and the MCP server). A shared package that imported an app would make every app depend on that app."
    governs = [ref.component("go_shared"), ref.component("models")]
}

ael.Decision("separate_python_containers") {
    title = "The Admin API and the MCP server do not import each other"
    statement = "apps/admin-api and apps/mcp-server never import each other; the MCP server reaches the Admin API over HTTP (mcp_server/admin_api_client.py)."
    rationale = "Derived from ADR-0009: the MCP server is a separate container that shares only the mintkey-models package and the code conventions with the Admin API."
    governs = [ref.component("admin_api"), ref.component("mcp_server")]
}

ael.Component("go_shared") {
    title = "Shared Go packages"
    statement = "audit, auditq, changes, otelinit, svcid, ulid and the vault client, used by the Go services. Go itself refuses an import of another module's internal/ packages; this rule also covers a service's other packages."
    forbids = [
        ael.Forbid(ref.component("broker")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("email_proxy")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("kong_syncer")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("proxy_plugin")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("ssh_proxy")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("vault_adapter")) { per = [ref.decision("shared_below_apps")] }
    ]
}

ael.Component("models") {
    title = "mintkey-models"
    statement = "The shared Python models package (mintkey_models). seed-job and audit-verify-job are loose scripts, not packages, so no import of them can be written or checked: they have no forbids edge."
    forbids = [
        ael.Forbid(ref.component("admin_api")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("mcp_server")) { per = [ref.decision("shared_below_apps")] }
        ael.Forbid(ref.component("mock_backend")) { per = [ref.decision("shared_below_apps")] }
    ]
}

ael.Component("broker") {
    title = "Credential broker"
    statement = "The apps/broker Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("email_proxy") {
    title = "Email proxy"
    statement = "The apps/email-proxy Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("kong_syncer") {
    title = "Kong syncer"
    statement = "The apps/kong-syncer Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("proxy_plugin") {
    title = "Egress proxy plugin"
    statement = "The apps/proxy-plugin Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("ssh_proxy") {
    title = "SSH proxy"
    statement = "The apps/ssh-proxy Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("vault_adapter") {
    title = "Vault adapter"
    statement = "The apps/vault-adapter Go service."
    uses = [ael.Use(ref.component("go_shared")) { purpose = "Audit, IDs, telemetry and the change channel." }]
}

ael.Component("admin_api") {
    title = "Admin REST API"
    statement = "The apps/admin-api Python app."
    uses = [ael.Use(ref.component("models")) { purpose = "Shared models, audit and roles." }]
    forbids = [ael.Forbid(ref.component("mcp_server")) { per = [ref.decision("separate_python_containers")] }]
}

ael.Component("mcp_server") {
    title = "MCP server"
    statement = "The apps/mcp-server Python app."
    uses = [ael.Use(ref.component("models")) { purpose = "Shared models." }]
    forbids = [ael.Forbid(ref.component("admin_api")) { per = [ref.decision("separate_python_containers")] }]
}

ael.Component("mock_backend") {
    title = "Mock backend"
    statement = "The apps/mock-backend Python app."
}

ael.Component("seed_job") {
    title = "Seed job"
    statement = "The apps/seed-job Python app."
}

ael.Component("audit_verify_job") {
    title = "Audit chain verify job"
    statement = "The apps/audit-verify-job Python app."
    uses = [ael.Use(ref.component("models")) { purpose = "The audit hash of mintkey_models." }]
}

ael.Component("admin_ui") {
    title = "Admin UI"
    statement = "The admin web app (apps/admin-ui). No boundary yet: a rule for it waits for the owner."
}

ael.Component("repo_tools") {
    title = "Repository scripts and tools"
    statement = "scripts/, tools/ and the root conftest.py."
}

impl.Bind(ref.component("go_shared")) { owns = [impl.glob("packages/go/**")] }
impl.Bind(ref.component("models")) { owns = [impl.glob("packages/python/**")] }
impl.Bind(ref.component("broker")) { owns = [impl.glob("apps/broker/**")] }
impl.Bind(ref.component("email_proxy")) { owns = [impl.glob("apps/email-proxy/**")] }
impl.Bind(ref.component("kong_syncer")) { owns = [impl.glob("apps/kong-syncer/**")] }
impl.Bind(ref.component("proxy_plugin")) { owns = [impl.glob("apps/proxy-plugin/**")] }
impl.Bind(ref.component("ssh_proxy")) { owns = [impl.glob("apps/ssh-proxy/**")] }
impl.Bind(ref.component("vault_adapter")) { owns = [impl.glob("apps/vault-adapter/**")] }
impl.Bind(ref.component("admin_api")) { owns = [impl.glob("apps/admin-api/**")] }
impl.Bind(ref.component("mcp_server")) { owns = [impl.glob("apps/mcp-server/**")] }
impl.Bind(ref.component("mock_backend")) { owns = [impl.glob("apps/mock-backend/**")] }
impl.Bind(ref.component("seed_job")) { owns = [impl.glob("apps/seed-job/**")] }
impl.Bind(ref.component("audit_verify_job")) { owns = [impl.glob("apps/audit-verify-job/**")] }
impl.Bind(ref.component("admin_ui")) { owns = [impl.glob("apps/admin-ui/**")] }
impl.Bind(ref.component("repo_tools")) { owns = [impl.glob("scripts/**"), impl.glob("tools/**"), impl.glob("conftest.py")] }
