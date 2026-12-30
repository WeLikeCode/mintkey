/**
 * Red tests for the Permissions resource's governance views (task 5.1).
 *
 * Covers the two scenarios of "Permissions show the grantor and the expiry":
 *   - the grantor / expiry columns and the decorated records
 *   - the `agent_id` and `grantor_agent_id` filters forwarded to admin-api
 *
 * The resource is loaded as it is; while the task is red, the new properties
 * and filter keys are missing, so the assertions fail (they do not raise a
 * TypeError before asserting).
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { PermissionsResource } from "../src/resources/permissions.js";
import { Components } from "../src/components/index.js";

interface FetchCall {
  url: string;
  init?: RequestInit;
}

const OPERATOR = {
  operatorId: "op_1",
  tenantId: "tenant_abc",
  sessionToken: "tok",
  csrfToken: "csrf",
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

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

afterEach(() => {
  vi.unstubAllGlobals();
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Permissions show the grantor and the expiry — C-95bfb769", () => {
  it("C-95bfb769: declares the grantor/expiry fields and decorates each fetched grant", async () => {
    const options = PermissionsResource.options ?? {};
    const listProperties = (options.listProperties ?? []) as string[];
    const showProperties = (options.showProperties ?? []) as string[];
    const properties = (options.properties ?? {}) as Record<
      string,
      { components?: { show?: unknown } }
    >;

    for (const path of [
      "expires_at",
      "expired",
      "grantor_type",
      "grantor_id",
      "grantor",
      "expiry",
      "expiry_state",
    ]) {
      expect(properties[path], `property ${path}`).toBeDefined();
    }

    expect(listProperties).toContain("expiry");
    expect(listProperties).toContain("grantor");
    expect(showProperties).toContain("expires_at");
    expect(showProperties).toContain("expiry");
    expect(showProperties).toContain("grantor_type");
    expect(showProperties).toContain("grantor");
    expect(properties.expiry?.components?.show).toBe(Components.GrantExpiryBadge);

    stubFetch(() =>
      jsonResponse({
        permissions: [
          {
            id: "perm_agent",
            agent_id: "agent_A",
            expired: true,
            expires_at: "2020-01-01T00:00:00+00:00",
            grantor_type: "agent",
            grantor_id: "agent_B",
          },
          {
            id: "perm_operator",
            agent_id: "agent_A",
            expires_at: null,
            grantor_type: "operator",
            grantor_id: "u1",
          },
          {
            id: "perm_uuid",
            agent_id: "6c3c950a-2e18-4ba9-8c89-5b875b1bf5bd",
            expires_at: null,
            grantor_type: "operator",
          },
        ],
      })
    );

    const records = await PermissionsResource.adminResource.find(
      {} as never,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(records).toHaveLength(3);
    const agentGrant = records.find((record) => record.get("id") === "perm_agent");
    const operatorGrant = records.find((record) => record.get("id") === "perm_operator");
    const uuidGrant = records.find((record) => record.get("id") === "perm_uuid");

    expect(agentGrant?.get("expiry_state")).toBe("expired");
    expect(agentGrant?.get("expiry")).toBe("Expired");
    expect(agentGrant?.get("grantor")).toBe("agent_B");

    expect(operatorGrant?.get("expiry_state")).toBe("none");
    expect(operatorGrant?.get("grantor")).toBe("operator");

    expect(uuidGrant?.get("agent_id")).toBe("agent_6c3c950a2e184ba98c895b875b1bf5bd");
  });
});

describe("The permissions filters reach admin-api — C-f21ac360", () => {
  it("C-f21ac360: forwards grantor_agent_id and agent_id to admin-api", async () => {
    const options = PermissionsResource.options ?? {};
    const filterProperties = (options.filterProperties ?? []) as string[];
    expect(filterProperties).toContain("grantor_agent_id");
    expect(filterProperties).toContain("agent_id");

    const filterKeys = PermissionsResource.adminResource._cfg.filterKeys ?? [];
    expect(filterKeys).toEqual(["q", "service_id", "agent_id", "grantor_agent_id"]);

    const calls = stubFetch(() => jsonResponse({ permissions: [] }));

    const filter = {
      filters: {
        grantor_agent_id: {
          path: "grantor_agent_id",
          property: {},
          value: "agent_B",
        },
        agent_id: { path: "agent_id", property: {}, value: "agent_A" },
      },
    };
    await PermissionsResource.adminResource.find(
      filter,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toContain("grantor_agent_id=agent_B");
    expect(calls[0].url).toContain("agent_id=agent_A");
  });
});
