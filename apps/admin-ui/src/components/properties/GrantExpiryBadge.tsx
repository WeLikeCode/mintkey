/**
 * GrantExpiryBadge — show-page property renderer for a grant's expiry label.
 *
 * The expiry state and label are decided by the server and the pure helpers;
 * this component only renders `record.params.expiry` and tags it with
 * `data-testid="grant-expiry-<state>"` from `record.params.expiry_state`.
 *
 * Source: openspec/changes/admin-ui-agent-governance/design.md (D2).
 */

import React from "react";
import { Text } from "@adminjs/design-system";

interface Props {
  record?: { params?: Record<string, unknown> };
}

const GrantExpiryBadge: React.FC<Props> = ({ record }) => {
  const state = String(record?.params?.expiry_state ?? "none");
  const label = record?.params?.expiry;

  return (
    <Text data-testid={`grant-expiry-${state}`}>
      {label === null || label === undefined || label === "" ? "—" : String(label)}
    </Text>
  );
};

export default GrantExpiryBadge;
