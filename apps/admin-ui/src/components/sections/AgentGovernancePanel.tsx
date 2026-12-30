/**
 * AgentGovernancePanel — show-page panel with an agent's governance data.
 *
 * Rendered as the virtual `_governance` show property on an agent. On mount it
 * calls the `governanceSummary` record action (the BFF read of the same name),
 * which answers `{ record, summary }`, and renders the five sections — owned
 * services, grants received, grants given, requests made and requests incoming
 * — plus any section that failed to load. A failed call or a response without
 * a summary renders one line and no section.
 *
 * Source: openspec/changes/admin-ui-agent-governance/design.md (D5).
 */

import React, { useEffect, useState } from "react";
import { Box, H3, Text } from "@adminjs/design-system";
// eslint-disable-next-line @typescript-eslint/ban-ts-comment
// @ts-ignore — adminjs re-exports ValueGroup from @adminjs/design-system
import { ValueGroup } from "@adminjs/design-system";
import { ApiClient } from "adminjs";

import GrantExpiryBadge from "../properties/GrantExpiryBadge.js";

interface GovernanceSummary {
  owned_services?: Array<Record<string, unknown>>;
  grants_received?: Array<Record<string, unknown>>;
  grants_given?: Array<Record<string, unknown>>;
  requests_made?: Array<Record<string, unknown>>;
  requests_incoming?: Array<Record<string, unknown>>;
  errors?: string[];
}

interface Props {
  record?: { id?: string | number; params?: Record<string, unknown> };
  resource?: { id: string };
  action?: { name?: string; label?: string; custom?: Record<string, unknown> };
}

type SectionKey =
  | "owned_services"
  | "grants_received"
  | "grants_given"
  | "requests_made"
  | "requests_incoming";

const SECTIONS: Array<{
  key: SectionKey;
  heading: string;
  testId: string;
}> = [
  { key: "owned_services", heading: "Owned services", testId: "owned-services" },
  { key: "grants_received", heading: "Grants received", testId: "grants-received" },
  { key: "grants_given", heading: "Grants given", testId: "grants-given" },
  { key: "requests_made", heading: "Requests made", testId: "requests-made" },
  { key: "requests_incoming", heading: "Requests incoming", testId: "requests-incoming" },
];

function rowLabel(item: Record<string, unknown>, index: number): string {
  const value =
    item.name ??
    item.service_slug ??
    item.action ??
    item.id ??
    item.service_id;
  return value === null || value === undefined || value === "" ? `row ${index + 1}` : String(value);
}

function rowDetail(item: Record<string, unknown>): string {
  const parts: string[] = [];
  if (item.grantor !== undefined) parts.push(`grantor: ${String(item.grantor)}`);
  if (item.status !== undefined) parts.push(`status: ${String(item.status)}`);
  if (item.reason !== undefined) parts.push(String(item.reason));
  return parts.join(" · ");
}

const AgentGovernancePanel: React.FC<Props> = ({ record, resource, action }) => {
  const recordId = String(record?.id ?? record?.params?.id ?? "");
  const actionName = action?.name ?? "governanceSummary";

  const [summary, setSummary] = useState<GovernanceSummary | null>(null);
  const [failed, setFailed] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      try {
        const api = new ApiClient();
        const response = await api.recordAction({
          resourceId: resource?.id ?? "",
          recordId,
          actionName,
          method: "get",
        });
        const data = response?.data as
          | { record?: unknown; summary?: GovernanceSummary }
          | undefined;
        if (cancelled) return;
        if (!data || !data.summary) {
          setFailed(true);
          setSummary(null);
        } else {
          setSummary(data.summary);
          setFailed(false);
        }
      } catch {
        if (cancelled) return;
        setFailed(true);
        setSummary(null);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    void load();
    return () => {
      cancelled = true;
    };
  }, [actionName, recordId, resource?.id]);

  if (failed) {
    return (
      <ValueGroup label="Governance">
        <Box data-testid="agent-governance-panel-error">
          <Text style={{ color: "#dc3545" }}>Could not load governance data.</Text>
        </Box>
      </ValueGroup>
    );
  }

  if (loading || !summary) {
    return (
      <ValueGroup label="Governance">
        <Box data-testid="agent-governance-panel-loading">
          <Text style={{ color: "#6c757d" }}>Loading governance…</Text>
        </Box>
      </ValueGroup>
    );
  }

  const errors = Array.isArray(summary.errors) ? summary.errors : [];

  return (
    <ValueGroup label="Governance">
      <Box data-testid="agent-governance-panel">
        {SECTIONS.map((section) => {
          const items = summary[section.key];
          const rows = Array.isArray(items) ? items : [];
          return (
            <Box key={section.key} mb="xl" data-testid={`governance-section-${section.testId}`}>
              <H3 mb="default">{section.heading}</H3>
              {rows.length === 0 ? (
                <Text style={{ color: "#6c757d", fontSize: 13 }}>None.</Text>
              ) : (
                <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
                  {rows.map((item, index) => (
                    <li key={String(item.id ?? `${section.key}-${index}`)}>
                      <span>{rowLabel(item, index)}</span>
                      {rowDetail(item) && (
                        <Text style={{ color: "#6c757d" }}> — {rowDetail(item)}</Text>
                      )}
                      {(section.key === "grants_received" || section.key === "grants_given") && (
                        <span style={{ marginLeft: 8 }}>
                          <GrantExpiryBadge record={{ params: item }} />
                        </span>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </Box>
          );
        })}
        {errors.length > 0 && (
          <Box data-testid="governance-errors">
            <H3 mb="default">Errors</H3>
            <ul style={{ margin: 0, paddingLeft: 18, fontSize: 13 }}>
              {errors.map((error) => (
                <li key={error}>
                  <Text style={{ color: "#dc3545" }}>{`Could not load ${error}.`}</Text>
                </li>
              ))}
            </ul>
          </Box>
        )}
      </Box>
    </ValueGroup>
  );
};

export default AgentGovernancePanel;
