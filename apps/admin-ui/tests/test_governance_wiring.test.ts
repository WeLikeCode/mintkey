/**
 * Red wiring test for the generic governance components (task 2.1).
 *
 * The components are only reachable from AdminJS when `src/components/index.ts`
 * registers them with the ComponentLoader. This file reads that source as text,
 * as the other wiring tests do.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import { describe, it, expect } from "vitest";
import * as fs from "node:fs";
import * as path from "node:path";

const COMPONENTS_INDEX = path.resolve(
  new URL(".", import.meta.url).pathname,
  "../src/components/index.ts"
);

const src = fs.readFileSync(COMPONENTS_INDEX, "utf-8");

function registered(name: string, registrationPath: string): boolean {
  const pattern = new RegExp(
    `componentLoader\\.add\\(\\s*["']${name}["']\\s*,\\s*["']${registrationPath.replace(
      /[.*+?^${}()|[\]\\]/g,
      "\\$&"
    )}["']\\s*\\)`
  );
  return pattern.test(src);
}

describe("governance components are registered — C-cebdae69", () => {
  it("C-cebdae69: registers PayloadActionForm, AgentGovernancePanel and GrantExpiryBadge", () => {
    expect(registered("PayloadActionForm", "./actions/PayloadActionForm")).toBe(true);
    expect(registered("AgentGovernancePanel", "./sections/AgentGovernancePanel")).toBe(true);
    expect(registered("GrantExpiryBadge", "./properties/GrantExpiryBadge")).toBe(true);
  });
});
