/**
 * Server-side read of an agent's governance data.
 *
 * One record action fetches the services the agent owns, the grants it has
 * received and given, and the access requests it made and received. Each read
 * is independent: a failing read leaves that section empty and records the
 * section name in `errors`, and the others still load.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

export interface GovernanceUrls {
  owned_services: string;
  grants_received: string;
  grants_given: string;
  requests_made: string;
  requests_incoming: string;
}

export interface GovernanceSummary {
  owned_services: unknown[];
  grants_received: unknown[];
  grants_given: unknown[];
  requests_made: unknown[];
  requests_incoming: unknown[];
  errors: string[];
}

interface CurrentAdmin {
  sessionToken?: string;
  isPlatformAdmin?: boolean;
}

interface GovernanceRead {
  key: keyof Omit<GovernanceSummary, "errors">;
  path: string;
  listKey: string;
}

/**
 * Build each session header on its own so a platform admin without a session
 * token still sends `X-Platform-Admin` alone.
 */
export function readHeaders(
  currentAdmin: CurrentAdmin | null | undefined
): Record<string, string> {
  const headers: Record<string, string> = {};
  const token = currentAdmin?.sessionToken;
  if (typeof token === "string" && token !== "") {
    headers.Cookie = `mintkey_session=${token}`;
  }
  if (currentAdmin?.isPlatformAdmin === true) {
    headers["X-Platform-Admin"] = "true";
  }
  return headers;
}

/** The five operator-API list paths, with both ids percent-encoded. */
export function governanceUrls(tenantId: string, agentId: string): GovernanceUrls {
  const tenant = encodeURIComponent(tenantId);
  const agent = encodeURIComponent(agentId);
  return {
    owned_services: `/v1/tenants/${tenant}/services?owner_agent_id=${agent}`,
    grants_received: `/v1/tenants/${tenant}/permissions?agent_id=${agent}`,
    grants_given: `/v1/tenants/${tenant}/permissions?grantor_agent_id=${agent}`,
    requests_made: `/v1/tenants/${tenant}/access-requests?requester_agent_id=${agent}`,
    requests_incoming: `/v1/tenants/${tenant}/access-requests?owner_agent_id=${agent}&status=pending`,
  };
}

const READS: Array<Omit<GovernanceRead, "path"> & { pathKey: keyof GovernanceUrls }> = [
  { key: "owned_services", pathKey: "owned_services", listKey: "services" },
  { key: "grants_received", pathKey: "grants_received", listKey: "permissions" },
  { key: "grants_given", pathKey: "grants_given", listKey: "permissions" },
  { key: "requests_made", pathKey: "requests_made", listKey: "access_requests" },
  { key: "requests_incoming", pathKey: "requests_incoming", listKey: "access_requests" },
];

/**
 * GET the five governance lists in parallel. A response that is not ok or a
 * fetch that throws gives an empty list for that section and one entry in
 * `errors`; it never stops the other reads.
 */
export async function fetchGovernanceSummary(input: {
  apiUrl: string;
  tenantId: string;
  agentId: string;
  currentAdmin: CurrentAdmin | null | undefined;
}): Promise<GovernanceSummary> {
  const { apiUrl, tenantId, agentId, currentAdmin } = input;
  const urls = governanceUrls(tenantId, agentId);
  const headers = readHeaders(currentAdmin);

  const summary: GovernanceSummary = {
    owned_services: [],
    grants_received: [],
    grants_given: [],
    requests_made: [],
    requests_incoming: [],
    errors: [],
  };

  await Promise.all(
    READS.map(async (read) => {
      try {
        const resp = await fetch(`${apiUrl}${urls[read.pathKey]}`, { headers });
        if (!resp.ok) {
          summary.errors.push(read.key);
          return;
        }
        const data = (await resp.json()) as Record<string, unknown>;
        const items = data[read.listKey];
        if (Array.isArray(items)) {
          summary[read.key] = items;
        }
      } catch {
        summary.errors.push(read.key);
      }
    })
  );

  return summary;
}
