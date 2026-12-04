/**
 * Red tests for the Access requests resource (task 6.1).
 *
 * Covers:
 *   - the configuration and registration of `AccessRequestsResource`
 *     ("Access requests have their own resource")
 *   - the `approveRequest` / `denyRequest` record actions ("An operator
 *     approves or denies a pending request")
 *
 * The production module is imported lazily per test so this file still
 * collects while the task is red: the missing module makes the assertion
 * below fail, instead of aborting the whole file at import time.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import * as fs from "node:fs";
import * as path from "node:path";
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
  custom?: { fields?: FieldDefinition[] };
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

const APP_INDEX_PATH = path.resolve(
  new URL(".", import.meta.url).pathname,
  "../src/index.ts"
);

// A computed specifier keeps TypeScript/static analysis from requiring the
// module in red; Vitest still resolves it relative to this test file at runtime.
const RESOURCE_MODULE = "../src/resources/access-requests.js";

async function loadAccessRequests(): Promise<Record<string, unknown> | null> {
  const specifier = RESOURCE_MODULE;
  try {
    return (await import(specifier)) as Record<string, unknown>;
  } catch {
    return null;
  }
}

const OPERATOR = {
  operatorId: "op_1",
  tenantId: "tenant_abc",
  sessionToken: "tok",
  csrfToken: "csrf",
};

function actions(options: Record<string, unknown>): Record<string, ActionShape> {
  return (options.actions ?? {}) as Record<string, ActionShape>;
}

function context() {
  return {
    currentAdmin: OPERATOR,
    record: {
      toJSON: () => ({
        id: "areq_X",
        params: { id: "areq_X" },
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
  if (typeof isVisible === "function") {
    return isVisible({ record: { params } }) === true;
  }
  return isVisible === true;
}

afterEach(() => {
  vi.unstubAllGlobals();
});

beforeEach(() => {
  vi.clearAllMocks();
});

describe("Access requests have their own resource — C-917c20bd", () => {
  it("C-917c20bd: declares the read-only resource, its columns, filters and status values", async () => {
    const module = await loadAccessRequests();
    expect(module, "access-requests module").not.toBeNull();
    if (!module) return;

    const resource = module.AccessRequestsResource as
      | {
          adminResource: {
            id: () => string;
            _cfg: {
              listPath: string;
              getPath?: string;
              listKey: string;
              filterKeys?: string[];
            };
          };
          options: Record<string, unknown>;
        }
      | undefined;
    expect(resource, "AccessRequestsResource export").toBeDefined();
    if (!resource) return;

    const adminResource = resource.adminResource;
    expect(adminResource.id()).toBe("access_requests");
    expect(adminResource._cfg.listPath).toBe("/v1/tenants/{tenantId}/access-requests");
    expect(adminResource._cfg.getPath).toBe("/v1/tenants/{tenantId}/access-requests/{id}");
    expect(adminResource._cfg.listKey).toBe("access_requests");
    expect(adminResource._cfg.filterKeys).toEqual([
      "status",
      "service_id",
      "requester_agent_id",
      "owner_agent_id",
    ]);

    const options = resource.options;
    expect((options.navigation as { name?: string } | undefined)?.name).toBe("Access requests");

    const resourceActions = actions(options);
    for (const name of ["new", "edit", "delete", "bulkDelete"]) {
      expect(resourceActions[name]?.isVisible, `${name} is hidden`).toBe(false);
    }

    expect(options.listProperties).toEqual([
      "created_at",
      "status",
      "service_slug",
      "requester_agent_name",
      "action",
      "requested_ttl",
      "pending_until",
    ]);

    const showProperties = (options.showProperties ?? []) as string[];
    expect(showProperties).toEqual(
      expect.arrayContaining([
        "reason",
        "decided_by_type",
        "decided_by_id",
        "decided_at",
        "decision_note",
        "grant_id",
      ])
    );

    const properties = (options.properties ?? {}) as Record<
      string,
      { availableValues?: Array<{ value: string }> }
    >;
    expect((properties.status?.availableValues ?? []).map((entry) => entry.value)).toEqual([
      "pending",
      "approved",
      "denied",
      "cancelled",
      "expired",
    ]);

    stubFetch(() =>
      jsonResponse({
        access_requests: [
          {
            id: "areq_1",
            actions: ["call"],
            requested_ttl_seconds: 3600,
            status: "pending",
          },
        ],
      })
    );

    const records = await adminResource.find(
      {} as never,
      {},
      { currentAdmin: OPERATOR } as never
    );

    expect(records).toHaveLength(1);
    expect(records[0].get("action")).toBe("call");
    expect(records[0].get("requested_ttl")).toBe("1 h");
  });

  it("C-917c20bd: registers AccessRequestsResource right after PermissionsResource in index.ts", () => {
    const source = fs.readFileSync(APP_INDEX_PATH, "utf-8");

    expect(source).toMatch(
      /import\s*\{\s*AccessRequestsResource\s*\}\s*from\s*["'][^"']*access-requests[^"']*["']/
    );

    const permissionsEntry = source.indexOf("PermissionsResource.adminResource");
    const accessRequestsEntry = source.indexOf("AccessRequestsResource.adminResource");

    expect(permissionsEntry).toBeGreaterThanOrEqual(0);
    expect(accessRequestsEntry).toBeGreaterThan(permissionsEntry);
  });
});

describe("An operator approves or denies a pending request — C-abfba307", () => {
  it("C-abfba307: approve posts the lifetime and note and shows the grant's expiry", async () => {
    const module = await loadAccessRequests();
    expect(module, "access-requests module").not.toBeNull();
    if (!module) return;

    const resource = module.AccessRequestsResource as
      | { options: Record<string, unknown> }
      | undefined;
    expect(resource, "AccessRequestsResource export").toBeDefined();
    if (!resource) return;

    const approve = actions(resource.options).approveRequest;
    expect(approve, "approveRequest action").toBeDefined();
    expect(approve?.component).toBe(Components.PayloadActionForm);
    expect((approve?.custom?.fields ?? []).map((field) => field.name)).toEqual([
      "ttl_seconds",
      "note",
    ]);

    const handler = approve?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    const calls = stubFetch(() =>
      jsonResponse({
        id: "areq_X",
        status: "approved",
        grant: {
          id: "perm_X",
          action: "call",
          expires_at: "2999-01-01T00:00:00+00:00",
        },
      })
    );

    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "areq_X" },
      payload: { ttl_seconds: "600", note: "ok" },
    });

    const result = await handler(request, response, ctx);

    expect(calls).toHaveLength(1);
    expect(
      calls[0].url.endsWith("/v1/tenants/tenant_abc/access-requests/areq_X/approve")
    ).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({
      ttl_seconds: 600,
      note: "ok",
    });
    expect(result.notice).toEqual({
      type: "success",
      message: "Approved; access ends 2999-01-01T00:00:00+00:00.",
    });
  });

  it("C-abfba307: deny posts only the note and shows the denial notice", async () => {
    const module = await loadAccessRequests();
    expect(module, "access-requests module").not.toBeNull();
    if (!module) return;

    const resource = module.AccessRequestsResource as
      | { options: Record<string, unknown> }
      | undefined;
    expect(resource, "AccessRequestsResource export").toBeDefined();
    if (!resource) return;

    const deny = actions(resource.options).denyRequest;
    expect(deny, "denyRequest action").toBeDefined();
    expect(deny?.component).toBe(Components.PayloadActionForm);
    expect((deny?.custom?.fields ?? []).map((field) => field.name)).toEqual(["note"]);

    const handler = deny?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    const calls = stubFetch(() => jsonResponse({ id: "areq_X", status: "denied" }));

    const { request, response, ctx } = post({
      method: "post",
      params: { recordId: "areq_X" },
      payload: { note: "no" },
    });

    const result = await handler(request, response, ctx);

    expect(calls).toHaveLength(1);
    expect(
      calls[0].url.endsWith("/v1/tenants/tenant_abc/access-requests/areq_X/deny")
    ).toBe(true);
    expect(calls[0].init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0].init?.body))).toEqual({ note: "no" });
    expect(result.notice).toEqual({ type: "success", message: "Request denied." });
  });
});

describe("Bad input and refusals on a pending request — C-a4def356", () => {
  it("C-a4def356: an invalid lifetime is refused without a call and a race surfaces the code", async () => {
    const module = await loadAccessRequests();
    expect(module, "access-requests module").not.toBeNull();
    if (!module) return;

    const resource = module.AccessRequestsResource as
      | { options: Record<string, unknown> }
      | undefined;
    expect(resource, "AccessRequestsResource export").toBeDefined();
    if (!resource) return;

    const approve = actions(resource.options).approveRequest;
    expect(approve, "approveRequest action").toBeDefined();
    const handler = approve?.handler;
    expect(handler).toBeDefined();
    if (!handler) return;

    const calls = stubFetch(() => jsonResponse({}, 200));
    const badCall = post({
      method: "post",
      params: { recordId: "areq_X" },
      payload: { ttl_seconds: "59" },
    });
    const bad = await handler(badCall.request, badCall.response, badCall.ctx);

    expect(calls).toHaveLength(0);
    expect(bad.notice).toEqual({
      type: "error",
      message: "Lifetime must be a whole number of seconds from 60 to 7776000.",
    });

    stubFetch(() =>
      jsonResponse(
        { "mintkey:code": "request_not_pending", status: "approved" },
        409
      )
    );
    const raceCall = post({
      method: "post",
      params: { recordId: "areq_X" },
      payload: {},
    });
    const race = await handler(raceCall.request, raceCall.response, raceCall.ctx);

    expect(race.notice).toEqual({
      type: "error",
      message: "This request is already approved.",
    });
  });

  it("C-a4def356: approve and deny are visible only while the request is pending", async () => {
    const module = await loadAccessRequests();
    expect(module, "access-requests module").not.toBeNull();
    if (!module) return;

    const resource = module.AccessRequestsResource as
      | { options: Record<string, unknown> }
      | undefined;
    expect(resource, "AccessRequestsResource export").toBeDefined();
    if (!resource) return;

    const resourceActions = actions(resource.options);
    const approve = resourceActions.approveRequest;
    const deny = resourceActions.denyRequest;
    expect(approve, "approveRequest action").toBeDefined();
    expect(deny, "denyRequest action").toBeDefined();

    expect(visibleFor(approve, { status: "pending" })).toBe(true);
    expect(visibleFor(approve, { status: "approved" })).toBe(false);
    expect(visibleFor(deny, { status: "pending" })).toBe(true);
    expect(visibleFor(deny, { status: "approved" })).toBe(false);
  });
});
