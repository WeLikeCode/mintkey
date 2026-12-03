/**
 * Pure helpers for the admin UI's agent-governance views.
 *
 * Every label, badge, decorated record and request body is decided here so the
 * behaviour is tested without a browser. Resources call these from
 * `recordTransform` and action handlers; components only render the result.
 *
 * Source: openspec/changes/admin-ui-agent-governance/specs/admin-ui-agent-governance/spec.md
 */

import { getCredentialStatus } from "./credential-status";

export interface ExpiryBadge {
  state: "none" | "active" | "expired";
  label: string;
}

export interface DecisionBody {
  ttl_seconds?: number;
  note?: string;
}

export type DecisionResult =
  | { ok: true; body: DecisionBody }
  | { ok: false; error: string };

export const AGENT_ROLE_VALUES: Array<{ value: string; label: string }> = [
  { value: "consumer", label: "Consumer" },
  { value: "publisher", label: "Publisher" },
];

const LIFETIME_ERROR = "Lifetime must be a whole number of seconds from 60 to 7776000.";
const NOTE_ERROR = "Note must be at most 500 characters.";
const MAX_TTL_SECONDS = 7776000;
const MIN_TTL_SECONDS = 60;
const MAX_NOTE_LENGTH = 500;

/** Only `publisher` is special; every other value falls back to `consumer`. */
export function normalizeRole(value: unknown): "consumer" | "publisher" {
  return value === "publisher" ? "publisher" : "consumer";
}

/** An absent or explicit `operators` owner means the platform operators. */
export function ownerLabel(ownerAgentId: unknown): string {
  if (
    ownerAgentId === null ||
    ownerAgentId === undefined ||
    ownerAgentId === "" ||
    ownerAgentId === "operators"
  ) {
    return "operators";
  }
  return String(ownerAgentId);
}

/** Reuse the credential status helper so the labels have one source. */
export function credentialLabel(service: Record<string, unknown>): string {
  return getCredentialStatus({
    auth_scheme: service.auth_scheme as string,
    current_key_version: service.current_key_version as number,
    status: service.status as string | undefined,
  }).label;
}

/**
 * The server decides expiry; the UI never compares the expiry with the
 * browser's clock.
 */
export function expiryBadge(grant: Record<string, unknown>): ExpiryBadge {
  if (grant.expired === true) {
    return { state: "expired", label: "Expired" };
  }
  const expiresAt = grant.expires_at;
  if (expiresAt === null || expiresAt === undefined) {
    return { state: "none", label: "No expiry" };
  }
  return { state: "active", label: `Expires ${String(expiresAt)}` };
}

export function grantorLabel(grant: Record<string, unknown>): string {
  if (grant.grantor_type === "agent") {
    const id = grant.grantor_id;
    if (id !== null && id !== undefined && String(id) !== "") {
      return String(id);
    }
    return "agent";
  }
  return "operator";
}

export function formatTtl(seconds: unknown): string {
  if (typeof seconds !== "number" || !Number.isFinite(seconds) || !Number.isInteger(seconds)) {
    return "—";
  }
  if (seconds > 0 && seconds % 86400 === 0) {
    return `${seconds / 86400} d`;
  }
  if (seconds > 0 && seconds % 3600 === 0) {
    return `${seconds / 3600} h`;
  }
  if (seconds > 0 && seconds % 60 === 0) {
    return `${seconds / 60} min`;
  }
  return `${seconds} s`;
}

export function decorateServiceRecord(item: Record<string, unknown>): Record<string, unknown> {
  return {
    ...item,
    owner: ownerLabel(item.owner_agent_id),
    credential: credentialLabel(item),
  };
}

export function decorateGrantRecord(item: Record<string, unknown>): Record<string, unknown> {
  const badge = expiryBadge(item);
  return {
    ...item,
    expiry: badge.label,
    expiry_state: badge.state,
    grantor: grantorLabel(item),
  };
}

export function decorateAccessRequestRecord(item: Record<string, unknown>): Record<string, unknown> {
  const actions = item.actions;
  const action =
    Array.isArray(actions) && actions.length > 0
      ? actions.map((entry) => String(entry)).join(", ")
      : "—";
  return {
    ...item,
    action,
    requested_ttl: formatTtl(item.requested_ttl_seconds),
  };
}

/** Missing, blank and `operators` all mean the service goes back to operators. */
export function transferBody(
  payload: Record<string, unknown> | undefined
): { to_agent_id: string | null } {
  const raw = payload?.to_agent_id;
  if (typeof raw !== "string") {
    return { to_agent_id: null };
  }
  const trimmed = raw.trim();
  if (trimmed === "" || trimmed === "operators") {
    return { to_agent_id: null };
  }
  return { to_agent_id: trimmed };
}

function parseLifetime(raw: unknown): number | null | "invalid" {
  // Absent (undefined/null) and an empty/blank string mean "use the default".
  if (raw === undefined || raw === null) return null;
  if (typeof raw === "number") {
    if (!Number.isInteger(raw) || raw < MIN_TTL_SECONDS || raw > MAX_TTL_SECONDS) {
      return "invalid";
    }
    return raw;
  }
  if (typeof raw === "string") {
    const trimmed = raw.trim();
    if (trimmed === "") return null;
    if (!/^\d+$/.test(trimmed)) return "invalid";
    const value = Number(trimmed);
    if (value < MIN_TTL_SECONDS || value > MAX_TTL_SECONDS) return "invalid";
    return value;
  }
  return "invalid";
}

export function decisionBody(
  payload: Record<string, unknown> | undefined,
  kind: "approve" | "deny"
): DecisionResult {
  const body: DecisionBody = {};

  if (kind === "approve") {
    const lifetime = parseLifetime(payload?.ttl_seconds);
    if (lifetime === "invalid") {
      return { ok: false, error: LIFETIME_ERROR };
    }
    if (lifetime !== null) {
      body.ttl_seconds = lifetime;
    }
  }

  const rawNote = payload?.note;
  if (typeof rawNote === "string") {
    const note = rawNote.trim();
    if (note.length > MAX_NOTE_LENGTH) {
      return { ok: false, error: NOTE_ERROR };
    }
    if (note !== "") {
      body.note = note;
    }
  }

  return { ok: true, body };
}

/** Turn the operator API's error body into a sentence, then its title, then the fallback. */
export function governanceErrorMessage(body: unknown, fallback: string): string {
  const record =
    body !== null && typeof body === "object" ? (body as Record<string, unknown>) : {};
  const code = record["mintkey:code"];

  if (typeof code === "string") {
    switch (code) {
      case "invalid_transfer_target": {
        if (record.reason === "agent_not_publisher") {
          return "The new owner must be an agent with the publisher role.";
        }
        if (record.reason === "agent_not_active") {
          return "The new owner must be an active agent.";
        }
        break;
      }
      case "request_not_pending":
        return `This request is already ${String(record.status)}.`;
      case "grant_conflict":
        return "The agent already holds a live grant with another expiry; revoke it first, or deny this request.";
      case "requester_not_active":
        return "The requesting agent is no longer active.";
      case "already_granted":
        return "The agent already holds a live grant for this service.";
      default:
        break;
    }
  }

  const title = record.title;
  if (typeof title === "string" && title.trim() !== "") {
    return title;
  }
  return fallback;
}
