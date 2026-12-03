/**
 * Red tests for the Agents resource's governance views (task 3.1).
 *
 * Covers:
 *   - the `role` column, filter and property values, and the `_governance`
 *     show property ("Agents show and filter the role")
 *   - the `makePublisher` / `makeConsumer` record actions ("An operator
 *     changes an agent's role")
 *   - the `governanceSummary` record action ("The agent page shows ownership,
 *     grants and requests")
 *
 * The resource is loaded as it is; while the task is red, the new properties
 * and actions are missing, so the assertions fail (they do not raise a
 * TypeError before asserting).
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { AgentsResource } from "../src/resources/agents.js";
import { Components } from "../src/components/index.js";

interface FetchCall {
  url: string;
  init?: RequestInit;
}

interface ActionShape {
  component?: unknown;
  custom?: { description?: string };
  handler?: (
    request: Record<string, unknown>,
    response: unknown,
    context: Record<string, unknown>
  ) => Promise<Record<string, unknown>>;
  isVisible?:
    | boolean
    | ((context: { record?: { params?: Record<string, unknown> } }) => boolean);
}

interface ActionRequest {
  method: string;
  params: Record<string, unknown>;
  payload?: Record<string, unknown>;
}

function actions(): Record<string, ActionShape> {
  return (AgentsResource.options?.actions ?? {}) as unknown as Record<string, ActionShape>;
}

function action(name: string): ActionShape | undefined {
  return actions()[name];
}

function context(currentAdmin: Record<string, unknown>) {
  return {
    currentAdmin,
    record: {
      toJSON: () => ({
        id: "agent_X",
        params: { id: "agent_X" },
        errors: {},
        populated: {},
      }),
    },
  };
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

function headerOf(call: FetchCall, name: string): string | null {
  return new Headers(call.init?.headers).get(name);
}

function post(request: ActionRequest, currentAdmin: Record<string, unknown> = OPERATOR) {
  return {
    request,
    response: {},
    ctx: context(currentAdmin),
  };
}

afterEach(() => {
  vi.unstubAllGlobals();
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Agents show and filter the role — C-e247119d", () => {
  it("C-e247119d: role is a column and a filter, is not editable, and forwards to admin-api", async () => {
    const options = AgentsResource.options ?? {};
    const listProperties = (options.listProperties ?? []) as string[];
    const showProperties = (options.showProperties ?? []) as string[];
    const editProperties = (options.editProperties ?? []) as string[];
    const filterProperties = (options.filterProperties ?? []) as string[];

    expect(listProperties).toContain("role");
    expect(showProperties).toContain("role");
    expect(filterProperties).toContain("role");
    expect(editProperties).not.toContain("role");

    const properties = (options.properties ?? {}) as Record<
      string,
      { availableValues?: Array<{ value: string; label?: string }> }
    >;
    const role = properties.role;
    expect(role).toBeDefined();
    expect((role?.availableValues ?? []).map((entry) => entry.value).sort()).toEqual([
      "consumer",
      "publisher",
    ]);

    expect(showProperties).toContain("_governance");

    const calls = stubFetch(() => jsonResponse({ agents: [{ id: "agent_1", role: "publisher" }] }));

    const filter = {
      filters: {
        role: { path: "role", property: {}, value: "publisher" },
      },
    };
    await AgentsResource.adminResource.find(
      filter,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toContain("role=publisher");
  });
});

describe("An operator changes an agent's role — C-d37fd439", () => {
  it("C-d37fd439: makePublisher PATCHes only the publisher role and answers the success notice", async () => {
    const makePublisher = action("makePublisher");
    expect(makePublisher, "makePublisher action").toBeDefined();
    expect(makePublisher?.component).toBe(Components.ConfirmAction);
    expect((makePublisher?.custom?.description ?? "").length).toBeGreaterThan(0);

    const handler = makePublisher?.handler;
    expect(handler).toBeDefined();

    const calls = stubFetch(() => jsonResponse({}, 200));
    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "agent_X" },
      payload: {},
    });

    const result = await handler!(request, response, ctx);

    expect(calls).toHaveLength(1);
    expect(calls[0].url.endsWith("/v1/tenants/tenant_abc/agents/agent_X")).toBe(true);
    expect(calls[0].init?.method).toBe("PATCH");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ role: "publisher" });
    expect(result.notice).toEqual({ type: "success", message: "Role set to publisher." });
  });

  it("C-d37fd439: makeConsumer PATCHes only the consumer role and answers the success notice", async () => {
    const makeConsumer = action("makeConsumer");
    expect(makeConsumer, "makeConsumer action").toBeDefined();
    expect(makeConsumer?.component).toBe(Components.ConfirmAction);
    expect((makeConsumer?.custom?.description ?? "").length).toBeGreaterThan(0);

    const handler = makeConsumer?.handler;
    expect(handler).toBeDefined();

    const calls = stubFetch(() => jsonResponse({}, 200));
    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "agent_X" },
      payload: {},
    });

    const result = await handler!(request, response, ctx);

    expect(calls).toHaveLength(1);
    expect(calls[0].url.endsWith("/v1/tenants/tenant_abc/agents/agent_X")).toBe(true);
    expect(calls[0].init?.method).toBe("PATCH");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ role: "consumer" });
    expect(result.notice).toEqual({ type: "success", message: "Role set to consumer." });
  });
});

describe("An operator changes an agent's role — C-30f98ad8", () => {
  it("C-30f98ad8: makePublisher is visible only for an active consumer", () => {
    const makePublisher = action("makePublisher");
    expect(makePublisher, "makePublisher action").toBeDefined();

    const isVisible = makePublisher?.isVisible;
    const visibleFor = (params: Record<string, unknown>): boolean => {
      if (typeof isVisible === "function") return isVisible({ record: { params } });
      return isVisible === true;
    };

    expect(visibleFor({ status: "active", role: "consumer" })).toBe(true);
    expect(visibleFor({ status: "active", role: "publisher" })).toBe(false);
    expect(visibleFor({ status: "revoked", role: "consumer" })).toBe(false);
  });

  it("C-30f98ad8: makeConsumer is visible only for a publisher", () => {
    const makeConsumer = action("makeConsumer");
    expect(makeConsumer, "makeConsumer action").toBeDefined();

    const isVisible = makeConsumer?.isVisible;
    const visibleFor = (params: Record<string, unknown>): boolean => {
      if (typeof isVisible === "function") return isVisible({ record: { params } });
      return isVisible === true;
    };

    expect(visibleFor({ status: "active", role: "consumer" })).toBe(false);
    expect(visibleFor({ status: "active", role: "publisher" })).toBe(true);
    expect(visibleFor({ status: "revoked", role: "consumer" })).toBe(false);
  });

  it("C-30f98ad8: a refusal surfaces the server's title as an error notice", async () => {
    const makePublisher = action("makePublisher");
    expect(makePublisher, "makePublisher action").toBeDefined();

    const handler = makePublisher?.handler;
    expect(handler).toBeDefined();

    stubFetch(() => jsonResponse({ title: "Agent not found" }, 404));
    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "agent_X" },
      payload: {},
    });

    const result = await handler!(request, response, ctx);

    expect(result.notice).toEqual({ type: "error", message: "Agent not found" });
  });
});

describe("The agent page shows ownership, grants and requests — C-6b3e48c6", () => {
  const EXPECTED_PATHS = [
    "/v1/tenants/tenant_abc/services?owner_agent_id=agent_X",
    "/v1/tenants/tenant_abc/permissions?agent_id=agent_X",
    "/v1/tenants/tenant_abc/permissions?grantor_agent_id=agent_X",
    "/v1/tenants/tenant_abc/access-requests?requester_agent_id=agent_X",
    "/v1/tenants/tenant_abc/access-requests?owner_agent_id=agent_X&status=pending",
  ];

  function governanceLists(url: string): Response {
    if (url.includes("/services?")) {
      return jsonResponse({ services: [{ id: "svc_owned" }] });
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
    return jsonResponse({ access_requests: [{ id: "areq_incoming" }] });
  }

  async function runSummary(currentAdmin: Record<string, unknown>) {
    const governanceSummary = action("governanceSummary");
    expect(governanceSummary, "governanceSummary action").toBeDefined();

    const handler = governanceSummary?.handler;
    expect(handler).toBeDefined();

    const { request, response, ctx } = post(
      {
        method: "get",
        params: { recordId: "agent_X" },
        payload: {},
      },
      currentAdmin
    );

    const result = await handler!(request, response, ctx);
    return result as { record?: unknown; summary?: { owned_services?: unknown[] } };
  }

  it("C-6b3e48c6: reads the five governance lists with the operator's cookie", async () => {
    const calls = stubFetch((url) => governanceLists(url));

    const result = await runSummary(OPERATOR);

    expect(calls).toHaveLength(5);
    const urls = calls.map((call) => call.url);
    for (const path of EXPECTED_PATHS) {
      expect(urls.some((url) => url.endsWith(path)), path).toBe(true);
    }
    for (const call of calls) {
      expect(headerOf(call, "cookie")).toBe("mintkey_session=tok");
      expect(headerOf(call, "x-platform-admin")).toBeNull();
    }
    expect(result.summary?.owned_services).toEqual([{ id: "svc_owned" }]);
  });

  it("C-6b3e48c6: adds X-Platform-Admin for a platform admin", async () => {
    const calls = stubFetch((url) => governanceLists(url));

    const result = await runSummary({ ...OPERATOR, isPlatformAdmin: true });

    expect(calls).toHaveLength(5);
    for (const call of calls) {
      expect(headerOf(call, "cookie")).toBe("mintkey_session=tok");
      expect(headerOf(call, "x-platform-admin")).toBe("true");
    }
    expect(result.summary?.owned_services).toEqual([{ id: "svc_owned" }]);
  });
});
