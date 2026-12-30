/**
 * Red tests for the pure agent-governance helpers (task 1.1).
 *
 * Every label, badge, decorated record and body is decided by a pure function
 * in `src/lib/agent-governance.ts`, so the behaviour is asserted without a
 * browser. The module is loaded through Vite's glob so that this file also
 * fails by assertion, not by a module-resolution error, while the module is
 * still missing.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import { describe, it, expect } from "vitest";

interface ExpiryBadge {
  state: "none" | "active" | "expired";
  label: string;
}

interface DecisionResult {
  ok: boolean;
  body?: { ttl_seconds?: number; note?: string };
  error?: string;
}

interface GovernanceModule {
  AGENT_ROLE_VALUES: Array<{ value: string; label: string }>;
  normalizeRole(value: unknown): "consumer" | "publisher";
  ownerLabel(ownerAgentId: unknown): string;
  credentialLabel(service: Record<string, unknown>): string;
  expiryBadge(grant: Record<string, unknown>): ExpiryBadge;
  grantorLabel(grant: Record<string, unknown>): string;
  formatTtl(seconds: unknown): string;
  decorateServiceRecord(item: Record<string, unknown>): Record<string, unknown>;
  decorateGrantRecord(item: Record<string, unknown>): Record<string, unknown>;
  decorateAccessRequestRecord(item: Record<string, unknown>): Record<string, unknown>;
  transferBody(payload: Record<string, unknown> | undefined): { to_agent_id: string | null };
  decisionBody(payload: Record<string, unknown> | undefined, kind: "approve" | "deny"): DecisionResult;
  governanceErrorMessage(body: unknown, fallback: string): string;
}

const LIFETIME_ERROR = "Lifetime must be a whole number of seconds from 60 to 7776000.";
const NOTE_ERROR = "Note must be at most 500 characters.";

const governanceModules = import.meta.glob("../src/lib/agent-governance.ts");

async function loadGovernance(): Promise<GovernanceModule> {
  const loader = governanceModules["../src/lib/agent-governance.ts"];
  expect(typeof loader, "apps/admin-ui/src/lib/agent-governance.ts must exist").toBe("function");
  if (typeof loader !== "function") {
    throw new Error("apps/admin-ui/src/lib/agent-governance.ts is missing");
  }
  return (await loader()) as GovernanceModule;
}

describe("agent-governance roles, owners and credentials — C-5e27da77", () => {
  it("C-5e27da77: normalizes roles, labels owners and describes services' credentials", async () => {
    const governance = await loadGovernance();

    expect(governance.AGENT_ROLE_VALUES.map((entry) => entry.value).sort()).toEqual([
      "consumer",
      "publisher",
    ]);

    expect(governance.normalizeRole("publisher")).toBe("publisher");
    expect(governance.normalizeRole("consumer")).toBe("consumer");
    expect(governance.normalizeRole("admin")).toBe("consumer");
    expect(governance.normalizeRole(undefined)).toBe("consumer");

    expect(governance.ownerLabel(null)).toBe("operators");
    expect(governance.ownerLabel(undefined)).toBe("operators");
    expect(governance.ownerLabel("")).toBe("operators");
    expect(governance.ownerLabel("operators")).toBe("operators");
    expect(governance.ownerLabel("agent_A")).toBe("agent_A");

    expect(
      governance.credentialLabel({ auth_scheme: "bearer_token", current_key_version: 0 })
    ).toBe("⚠ no credential");
    expect(
      governance.credentialLabel({ auth_scheme: "bearer_token", current_key_version: 2 })
    ).toBe("✓ configured v2");
    expect(governance.credentialLabel({ auth_scheme: "none", current_key_version: 0 })).toBe(
      "n/a (no auth)"
    );
  });
});

describe("agent-governance expiry badge and grantor — C-433347d2", () => {
  it("C-433347d2: follows the server's expired flag and never the clock", async () => {
    const governance = await loadGovernance();

    expect(
      governance.expiryBadge({
        expired: true,
        expires_at: "2020-01-01T00:00:00+00:00",
      })
    ).toEqual({ state: "expired", label: "Expired" });

    expect(
      governance.expiryBadge({
        expired: false,
        expires_at: "2999-01-01T00:00:00+00:00",
      })
    ).toEqual({ state: "active", label: "Expires 2999-01-01T00:00:00+00:00" });

    expect(governance.expiryBadge({ expires_at: null })).toEqual({
      state: "none",
      label: "No expiry",
    });
    expect(governance.expiryBadge({})).toEqual({ state: "none", label: "No expiry" });

    expect(
      governance.expiryBadge({
        expired: false,
        expires_at: "2000-01-01T00:00:00+00:00",
      })
    ).toEqual({ state: "active", label: "Expires 2000-01-01T00:00:00+00:00" });

    expect(governance.grantorLabel({ grantor_type: "agent", grantor_id: "agent_B" })).toBe(
      "agent_B"
    );
    expect(governance.grantorLabel({ grantor_type: "agent" })).toBe("agent");
    expect(governance.grantorLabel({ grantor_type: "operator", grantor_id: "u1" })).toBe(
      "operator"
    );
    expect(governance.grantorLabel({})).toBe("operator");
  });
});

describe("agent-governance lifetimes and decorated records — C-95f6c158", () => {
  it("C-95f6c158: formats lifetimes and adds the labels while keeping every original key", async () => {
    const governance = await loadGovernance();

    expect(governance.formatTtl(172800)).toBe("2 d");
    expect(governance.formatTtl(7200)).toBe("2 h");
    expect(governance.formatTtl(1800)).toBe("30 min");
    expect(governance.formatTtl(90)).toBe("90 s");
    expect(governance.formatTtl(0)).toBe("0 s");
    expect(governance.formatTtl("x")).toBe("—");
    expect(governance.formatTtl(null)).toBe("—");

    const service = {
      id: "svc_1",
      owner_agent_id: null,
      auth_scheme: "bearer_token",
      current_key_version: 0,
    };
    expect(governance.decorateServiceRecord(service)).toEqual({
      ...service,
      owner: "operators",
      credential: "⚠ no credential",
    });

    const grant = {
      id: "perm_1",
      expired: true,
      expires_at: "2020-01-01T00:00:00+00:00",
      grantor_type: "agent",
      grantor_id: "agent_B",
    };
    expect(governance.decorateGrantRecord(grant)).toEqual({
      ...grant,
      expiry: "Expired",
      expiry_state: "expired",
      grantor: "agent_B",
    });

    const request = {
      id: "areq_1",
      actions: ["call"],
      requested_ttl_seconds: 3600,
    };
    expect(governance.decorateAccessRequestRecord(request)).toEqual({
      ...request,
      action: "call",
      requested_ttl: "1 h",
    });
    expect(
      governance.decorateAccessRequestRecord({ actions: ["call", "read"] })
    ).toMatchObject({ action: "call, read" });
    expect(governance.decorateAccessRequestRecord({})).toMatchObject({
      action: "—",
      requested_ttl: "—",
    });
  });
});

describe("agent-governance transfer and decision bodies — C-7ff344df", () => {
  it("C-7ff344df: trims the transfer target and validates approve's lifetime and note", async () => {
    const governance = await loadGovernance();

    expect(governance.transferBody(undefined)).toEqual({ to_agent_id: null });
    expect(governance.transferBody({ to_agent_id: "" })).toEqual({ to_agent_id: null });
    expect(governance.transferBody({ to_agent_id: " operators " })).toEqual({
      to_agent_id: null,
    });
    expect(governance.transferBody({ to_agent_id: null })).toEqual({ to_agent_id: null });
    expect(governance.transferBody({ to_agent_id: "   " })).toEqual({ to_agent_id: null });
    expect(governance.transferBody({})).toEqual({ to_agent_id: null });
    expect(governance.transferBody({ to_agent_id: " agent_C " })).toEqual({
      to_agent_id: "agent_C",
    });

    expect(governance.decisionBody({ ttl_seconds: "3600", note: " ok " }, "approve")).toEqual({
      ok: true,
      body: { ttl_seconds: 3600, note: "ok" },
    });
    expect(governance.decisionBody({ ttl_seconds: "" }, "approve")).toEqual({
      ok: true,
      body: {},
    });

    for (const invalid of [59, "1.5", 3600.5, -60, "6e2", true]) {
      expect(governance.decisionBody({ ttl_seconds: invalid }, "approve")).toEqual({
        ok: false,
        error: LIFETIME_ERROR,
      });
    }

    expect(governance.decisionBody({ ttl_seconds: " 600 " }, "approve")).toEqual({
      ok: true,
      body: { ttl_seconds: 600 },
    });
    expect(governance.decisionBody({ ttl_seconds: "60" }, "approve")).toEqual({
      ok: true,
      body: { ttl_seconds: 60 },
    });
    expect(governance.decisionBody({ ttl_seconds: "7776000" }, "approve")).toEqual({
      ok: true,
      body: { ttl_seconds: 7776000 },
    });
    expect(governance.decisionBody({ ttl_seconds: "7776001" }, "approve")).toEqual({
      ok: false,
      error: LIFETIME_ERROR,
    });

    expect(governance.decisionBody({ note: "x".repeat(501) }, "approve")).toEqual({
      ok: false,
      error: NOTE_ERROR,
    });
    expect(governance.decisionBody({ note: "x".repeat(500) }, "approve")).toEqual({
      ok: true,
      body: { note: "x".repeat(500) },
    });
    expect(governance.decisionBody({ note: "   " }, "approve")).toEqual({
      ok: true,
      body: {},
    });

    expect(
      governance.decisionBody({ ttl_seconds: "99999999", note: "no" }, "deny")
    ).toEqual({ ok: true, body: { note: "no" } });
    expect(governance.decisionBody(undefined, "deny")).toEqual({ ok: true, body: {} });
  });
});

describe("agent-governance error messages — C-e7985fc2", () => {
  it("C-e7985fc2: maps the API's mintkey:code, then its title, then the fallback", async () => {
    const governance = await loadGovernance();

    expect(
      governance.governanceErrorMessage(
        {
          "mintkey:code": "invalid_transfer_target",
          reason: "agent_not_publisher",
        },
        "Failed"
      )
    ).toBe("The new owner must be an agent with the publisher role.");
    expect(
      governance.governanceErrorMessage(
        {
          "mintkey:code": "invalid_transfer_target",
          reason: "agent_not_active",
        },
        "Failed"
      )
    ).toBe("The new owner must be an active agent.");
    expect(
      governance.governanceErrorMessage(
        { "mintkey:code": "request_not_pending", status: "approved" },
        "Failed"
      )
    ).toBe("This request is already approved.");
    expect(
      governance.governanceErrorMessage({ "mintkey:code": "grant_conflict" }, "Failed")
    ).toBe("The agent already holds a live grant with another expiry; revoke it first, or deny this request.");
    expect(
      governance.governanceErrorMessage({ "mintkey:code": "requester_not_active" }, "Failed")
    ).toBe("The requesting agent is no longer active.");
    expect(
      governance.governanceErrorMessage({ "mintkey:code": "already_granted" }, "Failed")
    ).toBe("The agent already holds a live grant for this service.");

    expect(governance.governanceErrorMessage({ title: "Agent not found" }, "Failed")).toBe(
      "Agent not found"
    );
    expect(governance.governanceErrorMessage({ "mintkey:code": "not_found" }, "Failed")).toBe(
      "Failed"
    );
    expect(governance.governanceErrorMessage(null, "Failed")).toBe("Failed");
    expect(governance.governanceErrorMessage({}, "Failed")).toBe("Failed");
    expect(governance.governanceErrorMessage({ title: "" }, "Failed")).toBe("Failed");
  });
});
