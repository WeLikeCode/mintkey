/**
 * Red tests for the Audit Log filter's governance vocabulary (task 7.1).
 *
 * The audit filter lists event types, actor types and target types as
 * `availableValues`. The new governance event types, the `access_request`
 * target type and the `system` actor type must be added to those lists without
 * duplicating or dropping an existing entry, and every new event type must be a
 * key of the audit-event contract's `discriminator.mapping`.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-governance-views/spec.md
 */

import { describe, it, expect } from "vitest";
import * as fs from "node:fs";
import * as path from "node:path";
import { AuditResource } from "../src/resources/audit.js";

const SCHEMA_PATH = path.resolve(
  new URL(".", import.meta.url).pathname,
  "../../../docs/architecture/contracts/events/audit-event.schema.json"
);

interface PropertyShape {
  availableValues?: Array<{ value: string; label?: string }>;
}

function propertyValues(name: string): string[] {
  const properties = (AuditResource.options?.properties ?? {}) as Record<string, PropertyShape>;
  return (properties[name]?.availableValues ?? []).map((entry) => entry.value);
}

const NEW_EVENT_TYPES = [
  "agent.role.changed",
  "agent.operation.denied",
  "service.credential.set",
  "service.credential.cleared",
  "service.ownership_transferred",
  "access_request.created",
  "access_request.approved",
  "access_request.denied",
  "access_request.cancelled",
  "access_request.expired",
];

const OLD_EVENT_TYPES = [
  "agent.created",
  "agent.revoked",
  "agent.deleted",
  "agent.permission.granted",
  "agent.permission.revoked",
  "api_key.created",
  "api_key.revoked",
  "api_key.rotated",
  "audit.chain.tamper_acknowledged",
  "credential.registered",
  "credential.rotated",
  "credential.revoked",
  "platform_admin.access",
  "proxy.aud_mismatch_rejected",
  "proxy.error",
  "proxy.hit",
  "service.registered",
  "service.updated",
  "service.deleted",
  "settings.updated",
  "tenant.created",
  "tenant.updated",
  "tenant.deleted",
  "token.denied",
  "token.issued",
];

const OLD_TARGET_TYPES = [
  "admin_settings",
  "agent",
  "api_key",
  "audit_event",
  "credential",
  "permission",
  "proxy_request",
  "service",
  "tenant",
];

const OLD_ACTOR_TYPES = ["agent", "operator", "platform_admin", "proxy"];

function loadSchema(): {
  discriminator?: { mapping?: Record<string, string> };
} {
  return JSON.parse(fs.readFileSync(SCHEMA_PATH, "utf-8")) as {
    discriminator?: { mapping?: Record<string, string> };
  };
}

describe("AuditResource — governance vocabulary agrees with the contract", () => {
  it("C-adf912be: each new event type is listed exactly once, the old ones remain, and each is in the contract mapping", () => {
    const values = propertyValues("event_type");
    const mapping = loadSchema().discriminator?.mapping ?? {};

    for (const eventType of NEW_EVENT_TYPES) {
      expect(values.filter((value) => value === eventType)).toHaveLength(1);
      expect(mapping).toHaveProperty(eventType);
    }
    for (const eventType of OLD_EVENT_TYPES) {
      expect(values).toContain(eventType);
    }
    expect(new Set(values).size).toBe(values.length);
  });

  it("C-adf912be: the access_request target type is listed exactly once and the old target types remain", () => {
    const values = propertyValues("target_type");

    expect(values.filter((value) => value === "access_request")).toHaveLength(1);
    for (const targetType of OLD_TARGET_TYPES) {
      expect(values).toContain(targetType);
    }
    expect(new Set(values).size).toBe(values.length);
  });

  it("C-adf912be: the system actor type is listed exactly once and the old actor types remain", () => {
    const values = propertyValues("actor_type");

    expect(values.filter((value) => value === "system")).toHaveLength(1);
    for (const actorType of OLD_ACTOR_TYPES) {
      expect(values).toContain(actorType);
    }
    expect(new Set(values).size).toBe(values.length);
  });
});
