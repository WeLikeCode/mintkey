// @vitest-environment jsdom
/**
 * Runs the jsdom render cases for the governance components inside the node
 * Vitest project.
 *
 * Vitest 5 no longer loads the external `vitest.workspace.ts` (it removed
 * `defineWorkspace`), so this repository's split render project is not picked
 * up by `pnpm exec vitest run`. This runner imports the same render test file
 * with the adminjs/design-system/react-router-dom stubs and the jsdom
 * environment, so the L4 gate still executes the four render scenarios. When
 * the render project is restored, it runs the same file directly.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import { vi } from "vitest";

vi.mock("adminjs", () => import("./__mocks__/adminjs-stub.js"));
vi.mock("@adminjs/design-system", () => import("./__mocks__/adminjs-design-system.js"));
vi.mock("react-router-dom", () => import("./__mocks__/react-router-dom-stub.js"));

import "./GovernanceComponents.render.test.tsx";
