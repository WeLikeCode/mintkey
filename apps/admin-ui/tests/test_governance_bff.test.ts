/**
 * Red tests for the server-side governance read (task 1.2).
 *
 * `readHeaders`, `governanceUrls` and `fetchGovernanceSummary` are decided in
 * `src/lib/governance-bff.ts`; `fetch` is stubbed so the five reads and their
 * partial failure are tested without a browser or a live admin-api.
 *
 * The module is loaded through Vite's glob so that this file fails by
 * assertion, not by a module-resolution error, while the module is still
 * missing.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import { describe, it, expect, vi, afterEach } from "vitest";

interface GovernanceSummary {
  owned_services: unknown[];
  grants_received: unknown[];
  grants_given: unknown[];
  requests_made: unknown[];
  requests_incoming: unknown[];
  errors: unknown[];
}

interface CurrentAdmin {
  sessionToken?: string;
  isPlatformAdmin?: boolean;
}

interface GovernanceUrls {
  owned_services: string;
  grants_received: string;
  grants_given: string;
  requests_made: string;
  requests_incoming: string;
}

interface GovernanceBffModule {
  readHeaders(currentAdmin: CurrentAdmin | null | undefined): Record<string, string>;
  governanceUrls(tenantId: string, agentId: string): GovernanceUrls;
  fetchGovernanceSummary(input: {
    apiUrl: string;
    tenantId: string;
    agentId: string;
    currentAdmin: CurrentAdmin | null | undefined;
  }): Promise<GovernanceSummary>;
}

interface FetchCall {
  url: string;
  init?: RequestInit;
}

const bffModules = import.meta.glob("../src/lib/governance-bff.ts");

async function loadBff(): Promise<GovernanceBffModule> {
  const loader = bffModules["../src/lib/governance-bff.ts"];
  expect(typeof loader, "apps/admin-ui/src/lib/governance-bff.ts must exist").toBe("function");
  if (typeof loader !== "function") {
    throw new Error("apps/admin-ui/src/lib/governance-bff.ts is missing");
  }
  return (await loader()) as GovernanceBffModule;
}

const API_URL = "http://admin-api:8080";
const TENANT_ID = "tenant_abc";
const AGENT_ID = "agent_X";
const OPERATOR = { sessionToken: "tok" };

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

/** Stub `fetch`, record every call and answer through the given handler. */
function stubFetch(
  handler: (url: string, init?: RequestInit) => Response | Promise<Response>
): FetchCall[] {
  const calls: FetchCall[] = [];
  const mock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = input.toString();
    calls.push({ url, init });
    return handler(url, init);
  });
  vi.stubGlobal("fetch", mock);
  return calls;
}

function cookieOf(call: FetchCall): string | null {
  return new Headers(call.init?.headers).get("cookie");
}

/** Answer each of the five governance URLs with a distinct list. */
function governanceLists(url: string): Response {
  if (url.includes("/services?")) {
    return jsonResponse({ services: [{ id: "svc_1" }] });
  }
  if (url.includes("grantor_agent_id=")) {
    return jsonResponse({ permissions: [{ id: "perm_given" }] });
  }
  if (url.includes("/permissions?")) {
    return jsonResponse({ permissions: [{ id: "perm_received" }] });
  }
  if (url.includes("requester_agent_id=")) {
    return jsonResponse({ access_requests: [{ id: "areq_made" }] });
  }
  if (url.includes("/access-requests?")) {
    return jsonResponse({ access_requests: [{ id: "areq_incoming" }] });
  }
  return jsonResponse({});
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("governance BFF urls and headers — C-d3c4fe3f", () => {
  it("C-d3c4fe3f: returns the five paths and builds each session header on its own", async () => {
    const bff = await loadBff();

    expect(bff.governanceUrls("t1", "agent_A")).toEqual({
      owned_services: "/v1/tenants/t1/services?owner_agent_id=agent_A",
      grants_received: "/v1/tenants/t1/permissions?agent_id=agent_A",
      grants_given: "/v1/tenants/t1/permissions?grantor_agent_id=agent_A",
      requests_made: "/v1/tenants/t1/access-requests?requester_agent_id=agent_A",
      requests_incoming:
        "/v1/tenants/t1/access-requests?owner_agent_id=agent_A&status=pending",
    });

    // The ids are percent-encoded in every path.
    const encoded = bff.governanceUrls("t 1", "agent/A");
    expect(encoded.owned_services).toContain("/v1/tenants/t%201/services");
    expect(encoded.grants_received).toContain("agent_id=agent%2FA");
    expect(encoded.grants_given).toContain("grantor_agent_id=agent%2FA");
    expect(encoded.requests_made).toContain("requester_agent_id=agent%2FA");
    expect(encoded.requests_incoming).toContain("owner_agent_id=agent%2FA");

    expect(bff.readHeaders({ sessionToken: "tok" })).toEqual({
      Cookie: "mintkey_session=tok",
    });
    expect(bff.readHeaders({ sessionToken: "tok", isPlatformAdmin: true })).toEqual({
      Cookie: "mintkey_session=tok",
      "X-Platform-Admin": "true",
    });
    expect(bff.readHeaders(null)).toEqual({});
    expect(bff.readHeaders({ isPlatformAdmin: true })).toEqual({
      "X-Platform-Admin": "true",
    });
    expect(bff.readHeaders({ sessionToken: "" })).toEqual({});
  });
});

describe("governance BFF summary — C-35b599cc", () => {
  it("C-35b599cc: puts each list in its section and reports no errors", async () => {
    const bff = await loadBff();
    const calls = stubFetch((url) => governanceLists(url));

    const summary = await bff.fetchGovernanceSummary({
      apiUrl: API_URL,
      tenantId: TENANT_ID,
      agentId: AGENT_ID,
      currentAdmin: OPERATOR,
    });

    expect(summary).toEqual({
      owned_services: [{ id: "svc_1" }],
      grants_received: [{ id: "perm_received" }],
      grants_given: [{ id: "perm_given" }],
      requests_made: [{ id: "areq_made" }],
      requests_incoming: [{ id: "areq_incoming" }],
      errors: [],
    });

    const urls = bff.governanceUrls(TENANT_ID, AGENT_ID);
    expect(calls.map((call) => call.url).sort()).toEqual(
      Object.values(urls)
        .map((path) => `${API_URL}${path}`)
        .sort()
    );
    expect(calls).toHaveLength(5);
    for (const call of calls) {
      expect(cookieOf(call)).toBe("mintkey_session=tok");
    }
  });

  it("C-35b599cc: keeps the other three lists when a read fails and a read throws", async () => {
    const bff = await loadBff();
    const calls = stubFetch((url) => {
      if (url.includes("requester_agent_id=")) {
        return jsonResponse({ detail: "boom" }, 500);
      }
      if (url.includes("owner_agent_id=") && url.includes("status=pending")) {
        throw new Error("network down");
      }
      return governanceLists(url);
    });

    const summary = await bff.fetchGovernanceSummary({
      apiUrl: API_URL,
      tenantId: TENANT_ID,
      agentId: AGENT_ID,
      currentAdmin: OPERATOR,
    });

    expect(summary.owned_services).toEqual([{ id: "svc_1" }]);
    expect(summary.grants_received).toEqual([{ id: "perm_received" }]);
    expect(summary.grants_given).toEqual([{ id: "perm_given" }]);
    expect(summary.requests_made).toEqual([]);
    expect(summary.requests_incoming).toEqual([]);

    expect(summary.errors).toHaveLength(2);
    const errors = JSON.stringify(summary.errors);
    expect(errors).toContain("requests_made");
    expect(errors).toContain("requests_incoming");

    expect(calls).toHaveLength(5);
    for (const call of calls) {
      expect(cookieOf(call)).toBe("mintkey_session=tok");
    }
  });
});
