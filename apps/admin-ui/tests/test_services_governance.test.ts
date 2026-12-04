/**
 * Red tests for the Services resource's governance views (task 4.1).
 *
 * Covers the two scenarios of "Services show their owner and credential, and an
 * operator transfers them":
 *   - the `owner` / `credential` columns and the `owner_agent_id` filter
 *   - the `transferOwnership` record action (typed agent id, exact body, notice)
 *
 * The resource is loaded as it is; while the task is red, the new properties
 * and the action are missing, so the assertions fail (they do not raise a
 * TypeError before asserting).
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { ServicesResource } from "../src/resources/services.js";
import { Components } from "../src/components/index.js";

// The handlers write through signedFetch -> buildSignedRequest; keep the real
// signedFetch (which reads the mocked global fetch) and stub only the signer so
// no key file is read and the global fetch mock only sees the API call.
vi.mock("../src/lib/signed-request.js", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../src/lib/signed-request.js")>();
  return {
    ...actual,
    buildSignedRequest: vi.fn().mockResolvedValue("fake.jwt"),
  };
});

interface FetchCall {
  url: string;
  init?: RequestInit;
}

interface FieldDefinition {
  name: string;
  label: string;
  hint?: string;
}

interface ActionShape {
  component?: unknown;
  custom?: { description?: string; fields?: FieldDefinition[] };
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

const OPERATOR = {
  operatorId: "op_1",
  tenantId: "tenant_abc",
  sessionToken: "tok",
  csrfToken: "csrf",
};

function actions(): Record<string, ActionShape> {
  return (ServicesResource.options?.actions ?? {}) as unknown as Record<string, ActionShape>;
}

function action(name: string): ActionShape | undefined {
  return actions()[name];
}

function context(currentAdmin: Record<string, unknown> = OPERATOR) {
  return {
    currentAdmin,
    record: {
      toJSON: () => ({
        id: "svc_X",
        params: { id: "svc_X" },
        errors: {},
        populated: {},
      }),
    },
  };
}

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

function post(request: ActionRequest) {
  return { request, response: {}, ctx: context() };
}

function visibleFor(actionShape: ActionShape | undefined, params: Record<string, unknown>): boolean {
  const isVisible = actionShape?.isVisible;
  if (typeof isVisible === "function") return isVisible({ record: { params } });
  return isVisible === true;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Services show their owner and credential — C-b1136367", () => {
  it("C-b1136367: declares owner and credential and decorates each fetched record", async () => {
    const options = ServicesResource.options ?? {};
    const listProperties = (options.listProperties ?? []) as string[];
    const showProperties = (options.showProperties ?? []) as string[];

    expect(listProperties).toContain("owner");
    expect(listProperties).toContain("credential");
    expect(showProperties).toContain("owner");
    expect(showProperties).toContain("credential");

    stubFetch(() =>
      jsonResponse({
        services: [
          {
            id: "svc_operator",
            owner_agent_id: null,
            auth_scheme: "bearer_token",
            current_key_version: 0,
          },
          {
            id: "svc_agent",
            owner_agent_id: "agent_owner_1",
            auth_scheme: "bearer_token",
            current_key_version: 3,
          },
        ],
      })
    );

    const records = await ServicesResource.adminResource.find(
      {} as never,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(records).toHaveLength(2);
    const operatorRecord = records.find((record) => record.get("id") === "svc_operator");
    const agentRecord = records.find((record) => record.get("id") === "svc_agent");

    expect(operatorRecord?.get("owner")).toBe("operators");
    expect(operatorRecord?.get("credential")).toBe("⚠ no credential");
    expect(String(operatorRecord?.get("proxy_url"))).toContain("/v1/call/svc_operator/{path}");

    expect(agentRecord?.get("owner")).toBe("agent_owner_1");
    expect(agentRecord?.get("credential")).toBe("✓ configured v3");
    expect(String(agentRecord?.get("proxy_url"))).toContain("/v1/call/svc_agent/{path}");
  });

  it("C-b1136367: forwards the owner_agent_id filter to admin-api", async () => {
    const options = ServicesResource.options ?? {};
    const filterProperties = (options.filterProperties ?? []) as string[];
    expect(filterProperties).toContain("owner_agent_id");

    const calls = stubFetch(() => jsonResponse({ services: [] }));

    const filter = {
      filters: {
        owner_agent_id: { path: "owner_agent_id", property: {}, value: "operators" },
      },
    };
    await ServicesResource.adminResource.find(
      filter,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toContain("owner_agent_id=operators");
  });

  it("C-b1136367: shows the owner and credential per service and keeps proxy_url", async () => {
    const options = ServicesResource.options ?? {};
    const listProperties = (options.listProperties ?? []) as string[];
    const showProperties = (options.showProperties ?? []) as string[];
    const filterProperties = (options.filterProperties ?? []) as string[];

    expect(listProperties).toEqual(expect.arrayContaining(["owner", "credential"]));
    expect(showProperties).toEqual(expect.arrayContaining(["owner", "credential"]));
    expect(filterProperties).toContain("owner_agent_id");

    const calls = stubFetch(() =>
      jsonResponse({
        services: [
          {
            id: "svc_operator_2",
            owner_agent_id: null,
            auth_scheme: "bearer_token",
            current_key_version: 0,
          },
          {
            id: "svc_agent_2",
            owner_agent_id: "agent_owner_2",
            auth_scheme: "bearer_token",
            current_key_version: 3,
          },
        ],
      })
    );

    const records = await ServicesResource.adminResource.find(
      {
        filters: {
          owner_agent_id: { path: "owner_agent_id", property: {}, value: "operators" },
        },
      } as never,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(calls).toHaveLength(1);
    expect(calls[0].url).toContain("owner_agent_id=operators");

    const operatorRecord = records.find((record) => record.get("id") === "svc_operator_2");
    const agentRecord = records.find((record) => record.get("id") === "svc_agent_2");

    expect(operatorRecord?.get("owner")).toBe("operators");
    expect(operatorRecord?.get("credential")).toBe("⚠ no credential");
    expect(String(operatorRecord?.get("proxy_url"))).toContain("/v1/call/svc_operator_2/{path}");

    expect(agentRecord?.get("owner")).toBe("agent_owner_2");
    expect(agentRecord?.get("credential")).toBe("✓ configured v3");
    expect(String(agentRecord?.get("proxy_url"))).toContain("/v1/call/svc_agent_2/{path}");
  });
});

describe("An operator transfers a service — C-808b01c1", () => {
  it("C-808b01c1: posts exactly the trimmed agent id, then null for operators", async () => {
    const transfer = action("transferOwnership");
    expect(transfer, "transferOwnership action").toBeDefined();
    expect(transfer?.component).toBe(Components.PayloadActionForm);
    const fields = transfer?.custom?.fields ?? [];
    expect(fields.map((field) => field.name)).toEqual(["to_agent_id"]);

    const handler = transfer?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    const calls = stubFetch(() => jsonResponse({}, 200));

    const toAgentCall = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "agent_C" },
    });
    const toAgent = await handler(toAgentCall.request, toAgentCall.response, toAgentCall.ctx);

    const toOperatorsCall = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "" },
    });
    const toOperators = await handler(
      toOperatorsCall.request,
      toOperatorsCall.response,
      toOperatorsCall.ctx
    );

    expect(calls).toHaveLength(2);
    expect(calls[0].url.endsWith("/v1/tenants/tenant_abc/services/svc_X/transfer")).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ to_agent_id: "agent_C" });

    expect(calls[1].url.endsWith("/v1/tenants/tenant_abc/services/svc_X/transfer")).toBe(true);
    expect(calls[1].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[1].init?.body))).toEqual({ to_agent_id: null });

    expect(toAgent.notice).toEqual({
      type: "success",
      message: "Ownership transferred to agent_C.",
    });
    expect(toOperators.notice).toEqual({
      type: "success",
      message: "Ownership transferred to operators.",
    });
  });

  it("C-808b01c1: is visible for every service and shows the refusal in words", async () => {
    const transfer = action("transferOwnership");
    expect(transfer, "transferOwnership action").toBeDefined();

    expect(visibleFor(transfer, { status: "active" })).toBe(true);
    expect(visibleFor(transfer, { status: "disabled" })).toBe(true);

    const handler = transfer?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    stubFetch(() =>
      jsonResponse({ "mintkey:code": "invalid_transfer_target", reason: "agent_not_publisher" }, 422)
    );

    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "agent_consumer" },
    });
    const result = await handler(request, response, ctx);

    expect(result.notice).toEqual({
      type: "error",
      message: "The new owner must be an agent with the publisher role.",
    });
  });

  it("C-808b01c1: posts the typed owner, is visible on every service and reports a refusal", async () => {
    const transfer = action("transferOwnership");
    expect(transfer, "transferOwnership action").toBeDefined();
    expect(transfer?.component).toBe(Components.PayloadActionForm);
    const fields = transfer?.custom?.fields ?? [];
    expect(fields).toHaveLength(1);
    expect(fields[0]?.name).toBe("to_agent_id");

    const handler = transfer?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    expect(visibleFor(transfer, { status: "active" })).toBe(true);
    expect(visibleFor(transfer, { status: "disabled" })).toBe(true);

    const calls = stubFetch(() => jsonResponse({}, 200));

    const toAgentCall = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "agent_C" },
    });
    const toAgent = await handler(toAgentCall.request, toAgentCall.response, toAgentCall.ctx);

    const toOperatorsCall = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "" },
    });
    const toOperators = await handler(
      toOperatorsCall.request,
      toOperatorsCall.response,
      toOperatorsCall.ctx
    );

    expect(calls).toHaveLength(2);
    expect(calls[0].url.endsWith("/v1/tenants/tenant_abc/services/svc_X/transfer")).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ to_agent_id: "agent_C" });
    expect(calls[1].url.endsWith("/v1/tenants/tenant_abc/services/svc_X/transfer")).toBe(true);
    expect(calls[1].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[1].init?.body))).toEqual({ to_agent_id: null });

    expect(toAgent.notice).toEqual({
      type: "success",
      message: "Ownership transferred to agent_C.",
    });
    expect(toOperators.notice).toEqual({
      type: "success",
      message: "Ownership transferred to operators.",
    });

    stubFetch(() =>
      jsonResponse({ "mintkey:code": "invalid_transfer_target", reason: "agent_not_publisher" }, 422)
    );
    const refusedCall = post({
      method: "post",
      params: { recordId: "svc_X" },
      payload: { to_agent_id: "agent_consumer" },
    });
    const refused = await handler(
      refusedCall.request,
      refusedCall.response,
      refusedCall.ctx
    );
    expect(refused.notice).toEqual({
      type: "error",
      message: "The new owner must be an agent with the publisher role.",
    });
  });
});
