/**
 * PayloadActionForm — generic form for record actions that take a few inputs.
 *
 * AdminJS 7.x requires a `component:` on every custom action. Actions such as
 * transfer ownership, approve and deny need the operator to type a value, so
 * this component renders one text input per entry of `action.custom.fields`
 * (`{ name, label, hint? }`) and posts the raw string values by field name with
 * `ApiClient.recordAction`. The action handler validates them and answers a
 * notice; the failure path shows a fixed error notice and keeps what was typed.
 *
 * Source: openspec/changes/admin-ui-agent-governance/design.md (D6).
 */

import React, { useState } from "react";
import { Box, H3, Text, Button, Label, Input } from "@adminjs/design-system";
import { ApiClient } from "adminjs";

interface FieldDefinition {
  name: string;
  label: string;
  hint?: string;
}

interface PayloadActionFormProps {
  record?: { id?: string | number; params?: Record<string, unknown> };
  resource?: { id: string };
  action?: {
    name?: string;
    label?: string;
    custom?: { fields?: FieldDefinition[]; [key: string]: unknown };
  };
  [key: string]: unknown;
}

interface Notice {
  type: "success" | "error";
  message: string;
}

const PayloadActionForm = (props: Record<string, unknown>): React.ReactElement => {
  const { record, resource, action } = props as PayloadActionFormProps;
  const fields = action?.custom?.fields ?? [];

  const [values, setValues] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<Notice | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    setLoading(true);
    setNotice(null);
    try {
      const api = new ApiClient();
      const response = await api.recordAction({
        resourceId: resource?.id ?? "",
        recordId: String(record?.id ?? record?.params?.id ?? ""),
        actionName: action?.name ?? "",
        method: "post",
        data: { ...values },
      });
      const data = response?.data as
        | { notice?: { message?: string; type?: string } }
        | undefined;
      const message = data?.notice?.message ?? "Done";
      const type = data?.notice?.type === "error" ? "error" : "success";
      setNotice({ type, message });
    } catch {
      setNotice({ type: "error", message: "Request failed." });
    } finally {
      setLoading(false);
    }
  };

  const cancelHref = `/admin/resources/${resource?.id ?? ""}/records/${
    record?.id ?? record?.params?.id ?? ""
  }/show`;

  return (
    <Box variant="white" p="xxl" data-testid="payload-action-form">
      {action?.label && <H3 mb="lg">{action.label}</H3>}
      {notice && (
        <Box
          mb="lg"
          p="lg"
          data-testid="payload-action-notice"
          data-notice-type={notice.type}
          style={{
            background: notice.type === "success" ? "#d4edda" : "#f8d7da",
            border: `1px solid ${notice.type === "success" ? "#c3e6cb" : "#f5c6cb"}`,
            borderRadius: 4,
          }}
        >
          <Text>{notice.message}</Text>
        </Box>
      )}
      <Box mb="default">
        {fields.map((field) => {
          const id = `payload-action-field-${field.name}`;
          return (
            <Box key={field.name} mb="default">
              <Label htmlFor={id}>{field.label}</Label>
              <Input
                id={id}
                name={field.name}
                value={values[field.name] ?? ""}
                onChange={(event: React.ChangeEvent<HTMLInputElement>) =>
                  setValues((current) => ({
                    ...current,
                    [field.name]: event.target.value,
                  }))
                }
              />
              {field.hint && (
                <Text style={{ color: "#6c757d", fontSize: 12 }}>{field.hint}</Text>
              )}
            </Box>
          );
        })}
      </Box>
      <Box flex style={{ gap: 12 }}>
        <Button type="button" disabled={loading} onClick={handleSubmit}>
          {loading ? "Submitting…" : "Submit"}
        </Button>
        <Button as="a" href={cancelHref} variant="light">
          Cancel
        </Button>
      </Box>
    </Box>
  );
};

export default PayloadActionForm;
