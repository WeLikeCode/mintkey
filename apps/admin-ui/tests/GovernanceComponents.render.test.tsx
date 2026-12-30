// @vitest-environment jsdom
/**
 * Red render tests for the generic governance components (task 2.1).
 *
 * Covers the four render scenarios of "Generic components render the new
 * views":
 *   - PayloadActionForm posts the typed raw string values and shows the notice
 *   - PayloadActionForm keeps the typed values and shows an error notice when
 *     the call rejects
 *   - AgentGovernancePanel renders the summary sections and GrantExpiryBadge
 *     renders the expiry state
 *   - AgentGovernancePanel shows one failure line when the summary cannot load
 *
 * The components are loaded through Vite's glob so the file fails by assertion,
 * not by a module-resolution error, while the components do not exist yet.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import "@testing-library/jest-dom";

// recordAction is aliased to this stub by vitest.render.config.ts, the same
// module the components import from `adminjs`.
import { recordAction as mockRecordAction } from "./__mocks__/adminjs-stub.js";

interface FieldDefinition {
  name: string;
  label: string;
  hint?: string;
}

interface AnyProps {
  record?: { id?: string | number; params?: Record<string, unknown> };
  resource?: { id: string };
  action?: {
    name?: string;
    label?: string;
    custom?: { fields?: FieldDefinition[]; [key: string]: unknown };
  };
  [key: string]: unknown;
}

const formModules = import.meta.glob("../src/components/actions/PayloadActionForm.tsx");
const panelModules = import.meta.glob("../src/components/sections/AgentGovernancePanel.tsx");
const badgeModules = import.meta.glob("../src/components/properties/GrantExpiryBadge.tsx");

async function loadComponent(
  modules: Record<string, () => Promise<unknown>>,
  key: string
): Promise<React.ComponentType<AnyProps>> {
  const loader = modules[key];
  expect(typeof loader, `${key} must exist`).toBe("function");
  if (typeof loader !== "function") {
    throw new Error(`${key} is missing`);
  }
  const loaded = (await loader()) as { default: React.ComponentType<AnyProps> };
  return loaded.default;
}

const record = { id: "areq_X", params: { id: "areq_X" } };
const resource = { id: "access_requests" };

function renderForm(
  Component: React.ComponentType<AnyProps>,
  fields: FieldDefinition[]
): ReturnType<typeof render> {
  return render(
    <Component
      record={record}
      resource={resource}
      action={{
        name: "transferOwnership",
        label: "Transfer ownership",
        custom: { fields },
      }}
    />
  );
}

function summaryResponse(summary: Record<string, unknown>) {
  return { data: { record, summary } };
}

const AGENT_PROPS: AnyProps = {
  record: { id: "agent_X", params: { id: "agent_X" } },
  resource: { id: "agents" },
  action: { name: "governanceSummary", label: "Governance", custom: {} },
};

const SECTION_HEADINGS = [
  /owned services/i,
  /grants received/i,
  /grants given/i,
  /requests made/i,
  /requests incoming/i,
];

beforeEach(() => {
  mockRecordAction.mockReset();
});

describe("PayloadActionForm posts what was typed — C-cf828ad1", () => {
  it("C-cf828ad1: posts the raw string values by field name and shows the notice", async () => {
    const PayloadActionForm = await loadComponent(
      formModules,
      "../src/components/actions/PayloadActionForm.tsx"
    );
    mockRecordAction.mockResolvedValueOnce({
      data: { notice: { message: "Done", type: "success" } },
    });

    await act(async () => {
      renderForm(PayloadActionForm, [
        { name: "ttl_seconds", label: "Lifetime" },
        { name: "note", label: "Note" },
      ]);
    });

    const lifetime = screen.getByLabelText("Lifetime");
    const note = screen.getByLabelText("Note");
    await act(async () => {
      fireEvent.change(lifetime, { target: { value: "600" } });
      fireEvent.change(note, { target: { value: "ok" } });
    });

    const submit = screen.getByRole("button", { name: /submit/i });
    await act(async () => {
      fireEvent.click(submit);
    });

    await waitFor(() => {
      expect(mockRecordAction).toHaveBeenCalledTimes(1);
    });
    const call = mockRecordAction.mock.calls[0][0] as {
      method?: string;
      data?: Record<string, unknown>;
    };
    expect(call.method).toBe("post");
    expect(call.data).toEqual({ ttl_seconds: "600", note: "ok" });

    expect(await screen.findByText("Done")).toBeInTheDocument();
  });
});

describe("PayloadActionForm reports a failed call — C-0bfed92b", () => {
  it("C-0bfed92b: shows the error notice and keeps the typed values", async () => {
    const PayloadActionForm = await loadComponent(
      formModules,
      "../src/components/actions/PayloadActionForm.tsx"
    );
    mockRecordAction.mockRejectedValueOnce(new Error("network down"));

    await act(async () => {
      renderForm(PayloadActionForm, [
        { name: "ttl_seconds", label: "Lifetime" },
        { name: "note", label: "Note" },
      ]);
    });

    const lifetime = screen.getByLabelText("Lifetime") as HTMLInputElement;
    const note = screen.getByLabelText("Note") as HTMLInputElement;
    await act(async () => {
      fireEvent.change(lifetime, { target: { value: "600" } });
      fireEvent.change(note, { target: { value: "ok" } });
    });

    const submit = screen.getByRole("button", { name: /submit/i });
    await act(async () => {
      fireEvent.click(submit);
    });

    const notice = await screen.findByTestId("payload-action-notice");
    expect(notice).toHaveAttribute("data-notice-type", "error");
    expect(notice).toHaveTextContent("Request failed.");

    expect((screen.getByLabelText("Lifetime") as HTMLInputElement).value).toBe("600");
    expect((screen.getByLabelText("Note") as HTMLInputElement).value).toBe("ok");
  });
});

describe("AgentGovernancePanel and GrantExpiryBadge — C-29247488", () => {
  it("C-29247488: shows the summary rows, the expired grant badge and the error entry", async () => {
    const AgentGovernancePanel = await loadComponent(
      panelModules,
      "../src/components/sections/AgentGovernancePanel.tsx"
    );
    const GrantExpiryBadge = await loadComponent(
      badgeModules,
      "../src/components/properties/GrantExpiryBadge.tsx"
    );

    mockRecordAction.mockResolvedValueOnce(
      summaryResponse({
        owned_services: [{ id: "svc_gov_payments", name: "svc_gov_payments" }],
        grants_received: [
          {
            id: "perm_1",
            action: "call",
            expiry: "Expired",
            expiry_state: "expired",
            grantor: "agent_B",
          },
        ],
        grants_given: [],
        requests_made: [],
        requests_incoming: [],
        errors: ["requests_incoming"],
      })
    );

    await act(async () => {
      render(<AgentGovernancePanel {...AGENT_PROPS} />);
    });

    expect(mockRecordAction).toHaveBeenCalledWith(
      expect.objectContaining({
        actionName: "governanceSummary",
        recordId: "agent_X",
      })
    );

    const serviceRows = await screen.findAllByText(/svc_gov_payments/);
    expect(serviceRows.length).toBeGreaterThan(0);

    const expiredBadge = await screen.findByTestId("grant-expiry-expired");
    expect(expiredBadge).toHaveTextContent("Expired");

    const errorEntries = await screen.findAllByText(/requests_incoming/);
    expect(errorEntries.length).toBeGreaterThan(0);

    const rendered = render(
      <GrantExpiryBadge
        record={{
          params: {
            expiry: "Expires 2999-01-01T00:00:00+00:00",
            expiry_state: "active",
          },
        }}
      />
    );
    const activeBadge = screen.getByTestId("grant-expiry-active");
    expect(activeBadge).toHaveTextContent("Expires 2999-01-01T00:00:00+00:00");
    rendered.unmount();
  });
});

describe("AgentGovernancePanel cannot load the summary — C-72df5901", () => {
  it("C-72df5901: shows the single failure line and no section when rejected or without a summary", async () => {
    const AgentGovernancePanel = await loadComponent(
      panelModules,
      "../src/components/sections/AgentGovernancePanel.tsx"
    );

    mockRecordAction.mockRejectedValueOnce(new Error("network down"));
    const first = render(<AgentGovernancePanel {...AGENT_PROPS} />);

    expect(await screen.findByText("Could not load governance data.")).toBeInTheDocument();
    for (const heading of SECTION_HEADINGS) {
      expect(screen.queryByText(heading)).not.toBeInTheDocument();
    }
    first.unmount();

    mockRecordAction.mockResolvedValueOnce({ data: {} });
    render(<AgentGovernancePanel {...AGENT_PROPS} />);

    expect(await screen.findByText("Could not load governance data.")).toBeInTheDocument();
    for (const heading of SECTION_HEADINGS) {
      expect(screen.queryByText(heading)).not.toBeInTheDocument();
    }
  });
});
