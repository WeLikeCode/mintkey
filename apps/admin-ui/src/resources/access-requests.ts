/**
 * AdminJS Access requests resource — agent-access-requests.
 *
 * READ: list and show access requests via RestResource.
 * WRITE: approve / deny a pending request via apiWrite (session + CSRF).
 *
 * Every label and request body is decided by the pure helpers in
 * `src/lib/agent-governance.ts`; the resource only wires them to AdminJS.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { actionOptions, propertyOptions } from "../lib/admin-options.js";
import type { ResourceWithOptions } from "adminjs";
import { RestResource } from "../lib/rest-resource.js";
import { apiWrite, operatorOptsFromAdmin, tenantIdFromAdmin } from "../lib/api-client.js";
import { recordJSON } from "../lib/record-helpers.js";
import { Components } from "../components/index.js";
import {
  decisionBody,
  decorateAccessRequestRecord,
  governanceErrorMessage,
} from "../lib/agent-governance.js";

const _accessRequestsResource = new RestResource({
  id: "access_requests",
  name: "Access requests",
  listPath: "/v1/tenants/{tenantId}/access-requests",
  getPath: "/v1/tenants/{tenantId}/access-requests/{id}",
  listKey: "access_requests",
  idField: "id",
  filterKeys: ["status", "service_id", "requester_agent_id", "owner_agent_id"],
  properties: [
    { path: "id", type: "string", isId: true },
    { path: "service_id", type: "string" },
    { path: "service_slug", type: "string" },
    { path: "requester_agent_id", type: "string" },
    { path: "requester_agent_name", type: "string" },
    { path: "actions", type: "mixed" },
    { path: "reason", type: "string" },
    { path: "requested_ttl_seconds", type: "number" },
    { path: "status", type: "string" },
    { path: "decided_by_type", type: "string" },
    { path: "decided_by_id", type: "string" },
    { path: "decided_at", type: "datetime" },
    { path: "decision_note", type: "string" },
    { path: "grant_id", type: "string" },
    { path: "created_at", type: "datetime" },
    { path: "pending_until", type: "datetime" },
    // Virtual display columns decorated from `actions` / `requested_ttl_seconds`.
    { path: "action", type: "string" },
    { path: "requested_ttl", type: "string" },
  ],
  // The list returns the request with its actions array and TTL seconds; the
  // decorator adds the human-readable action and requested_ttl columns.
  recordTransform: (item: Record<string, unknown>): Record<string, unknown> =>
    decorateAccessRequestRecord(item),
});

export const AccessRequestsResource: ResourceWithOptions & {
  adminResource: typeof _accessRequestsResource;
} = {
  resource: _accessRequestsResource.resource,
  adminResource: _accessRequestsResource,
  options: {
    navigation: { name: "Access requests", icon: "Inbox" },
    listProperties: [
      "created_at",
      "status",
      "service_slug",
      "requester_agent_name",
      "action",
      "requested_ttl",
      "pending_until",
    ],
    showProperties: [
      "id",
      "created_at",
      "status",
      "service_id",
      "service_slug",
      "requester_agent_id",
      "requester_agent_name",
      "actions",
      "action",
      "requested_ttl_seconds",
      "requested_ttl",
      "reason",
      "pending_until",
      "decided_by_type",
      "decided_by_id",
      "decided_at",
      "decision_note",
      "grant_id",
    ],
    filterProperties: ["status", "service_id", "requester_agent_id", "owner_agent_id"],
    properties: propertyOptions({
      status: {
        isVisible: { list: true, show: true, edit: false, new: false, filter: true },
        label: "Status",
        description: "Where the request stands: pending requests can still be approved or denied.",
        availableValues: [
          { value: "pending", label: "pending" },
          { value: "approved", label: "approved" },
          { value: "denied", label: "denied" },
          { value: "cancelled", label: "cancelled" },
          { value: "expired", label: "expired" },
        ],
      },
      action: {
        isVisible: { list: true, show: true, edit: false, new: false, filter: false },
        label: "Actions",
        description: "The actions the requesting agent asked to perform on the service.",
      },
      requested_ttl: {
        isVisible: { list: true, show: true, edit: false, new: false, filter: false },
        label: "Requested lifetime",
        description: "The lifetime the requester asked for, formatted from the requested seconds.",
      },
      requested_ttl_seconds: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Requested lifetime (seconds)",
      },
      reason: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Reason",
        description: "Why the requester says it needs access.",
      },
      decided_by_type: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Decided by type",
      },
      decided_by_id: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Decided by",
      },
      decided_at: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Decided at",
      },
      decision_note: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Decision note",
      },
      grant_id: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: false },
        label: "Grant",
        description: "The grant created by an approval.",
      },
      service_id: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: true },
        label: "Service (ID)",
      },
      requester_agent_id: {
        isVisible: { list: false, show: true, edit: false, new: false, filter: true },
        label: "Requester agent (ID)",
      },
      owner_agent_id: {
        isVisible: { list: false, show: false, edit: false, new: false, filter: true },
        label: "Owner agent (ID)",
        description: "Filter requests for services owned by this agent. Paste an agent_… wire ID.",
      },
    }),
    actions: actionOptions({
      new: { isVisible: false },
      edit: { isVisible: false },
      delete: { isVisible: false },
      bulkDelete: { isVisible: false },
      approveRequest: {
        actionType: "record",
        component: Components.PayloadActionForm,
        label: "Approve",
        icon: "Check",
        custom: {
          fields: [
            {
              name: "ttl_seconds",
              label: "Lifetime (seconds)",
              hint: "How long the grant lasts, from 60 to 7776000 seconds. Leave empty to use the service default.",
            },
            {
              name: "note",
              label: "Note",
              hint: "Optional note recorded on the decision (at most 500 characters).",
            },
          ],
        },
        isVisible: (context) => {
          const rec = context.record as { params?: Record<string, unknown> } | undefined;
          return rec?.params?.status === "pending";
        },
        handler: async (request, _response, context) => {
          if (request.method === "get") {
            return { record: await recordJSON(context) };
          }

          const decision = decisionBody(request.payload, "approve");
          if (!decision.ok) {
            return {
              record: await recordJSON(context),
              notice: { message: decision.error, type: "error" },
            };
          }

          const { currentAdmin } = context;
          const tenantId = tenantIdFromAdmin(currentAdmin);
          const requestId = request.params.recordId ?? "";
          const operatorOpts = operatorOptsFromAdmin(currentAdmin as Record<string, unknown>);

          const resp = await apiWrite(
            `/v1/tenants/${tenantId}/access-requests/${requestId}/approve`,
            "POST",
            decision.body,
            operatorOpts
          );

          const body = (await resp.json().catch(() => ({}))) as {
            grant?: { expires_at?: string };
            title?: string;
          };

          if (!resp.ok) {
            return {
              record: await recordJSON(context),
              notice: {
                message: governanceErrorMessage(body, "Failed to decide the request"),
                type: "error",
              },
            };
          }

          return {
            record: await recordJSON(context),
            notice: {
              message: `Approved; access ends ${body.grant?.expires_at}.`,
              type: "success",
            },
          };
        },
      },
      denyRequest: {
        actionType: "record",
        component: Components.PayloadActionForm,
        label: "Deny",
        icon: "X",
        custom: {
          fields: [
            {
              name: "note",
              label: "Note",
              hint: "Optional note recorded on the decision (at most 500 characters).",
            },
          ],
        },
        isVisible: (context) => {
          const rec = context.record as { params?: Record<string, unknown> } | undefined;
          return rec?.params?.status === "pending";
        },
        handler: async (request, _response, context) => {
          if (request.method === "get") {
            return { record: await recordJSON(context) };
          }

          const decision = decisionBody(request.payload, "deny");
          if (!decision.ok) {
            return {
              record: await recordJSON(context),
              notice: { message: decision.error, type: "error" },
            };
          }

          const { currentAdmin } = context;
          const tenantId = tenantIdFromAdmin(currentAdmin);
          const requestId = request.params.recordId ?? "";
          const operatorOpts = operatorOptsFromAdmin(currentAdmin as Record<string, unknown>);

          const resp = await apiWrite(
            `/v1/tenants/${tenantId}/access-requests/${requestId}/deny`,
            "POST",
            decision.body,
            operatorOpts
          );

          if (!resp.ok) {
            const body = await resp.json().catch(() => ({}));
            return {
              record: await recordJSON(context),
              notice: {
                message: governanceErrorMessage(body, "Failed to decide the request"),
                type: "error",
              },
            };
          }

          return {
            record: await recordJSON(context),
            notice: { message: "Request denied.", type: "success" },
          };
        },
      },
    }),
  },
};
