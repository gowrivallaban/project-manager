import { useState } from "react";
import { App as AntApp, Space, Tooltip, Typography } from "antd";
import { MailOutlined, RobotOutlined } from "@ant-design/icons";
import { useConfig } from "../config/ConfigContext";
import { draftEmail } from "../api/endpoints/ai";

export interface ContactContext {
  project_name?: string;
  section?: string;
  item_title?: string;
  due_date?: string;
  status?: string;
}

function fill(template: string, vars: Record<string, string>): string {
  return template.replace(/\{(\w+)\}/g, (_, key) => vars[key] ?? "");
}

interface Props {
  name?: string | null;
  employeeId?: string | null;
  templateKey?: string;
  context?: ContactContext;
}

/**
 * Renders "Name (E123) ✉" where the mail icon opens a mailto: built from the
 * YAML address pattern + a page-context-aware template. When AI is enabled, a
 * robot icon drafts the email body with the assistant before opening mailto.
 */
export default function EmployeeContact({
  name,
  employeeId,
  templateKey = "default",
  context = {},
}: Props) {
  const config = useConfig();
  const { message } = AntApp.useApp();
  const [drafting, setDrafting] = useState(false);

  if (!name && !employeeId) return <Typography.Text type="secondary">—</Typography.Text>;

  const label = [name, employeeId ? `(${employeeId})` : null].filter(Boolean).join(" ");
  if (!employeeId) return <span>{label}</span>;

  const address = fill(config.email.address_pattern, { employee_id: employeeId });
  const tpl = config.email.templates[templateKey] ?? config.email.templates.default;
  const vars: Record<string, string> = {
    employee_name: name ?? "",
    employee_id: employeeId,
    project_name: context.project_name ?? "",
    section: context.section ?? "",
    item_title: context.item_title ?? "",
    due_date: context.due_date ?? "",
    status: context.status ?? "",
  };
  const subject = fill(tpl.subject, vars);
  const body = fill(tpl.body, vars);
  const mailto = `mailto:${address}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;

  const openMailto = (subj: string, bod: string) => {
    window.location.href = `mailto:${address}?subject=${encodeURIComponent(subj)}&body=${encodeURIComponent(bod)}`;
  };

  const draftWithAI = async () => {
    setDrafting(true);
    try {
      const contextText = [
        context.project_name && `Project: ${context.project_name}`,
        context.section && `Section: ${context.section}`,
        context.item_title && `Item: ${context.item_title}`,
        context.status && `Status: ${context.status}`,
        context.due_date && `Due: ${context.due_date}`,
        `Recipient role/name: ${name ?? employeeId}`,
      ]
        .filter(Boolean)
        .join("\n");
      const res = await draftEmail({
        context: contextText || subject,
        to_name: name ?? undefined,
        subject_hint: subject,
      });
      openMailto(res.subject, res.body);
    } catch {
      message.error("Could not draft the email");
    } finally {
      setDrafting(false);
    }
  };

  return (
    <Space size={4}>
      <span>{label}</span>
      <Tooltip title={`Email ${address}`}>
        <a href={mailto}>
          <MailOutlined />
        </a>
      </Tooltip>
      {config.ai?.enabled && (
        <Tooltip title="Draft this email with AI">
          <a
            onClick={(e) => {
              e.preventDefault();
              if (!drafting) void draftWithAI();
            }}
            style={{ opacity: drafting ? 0.5 : 1 }}
          >
            <RobotOutlined />
          </a>
        </Tooltip>
      )}
    </Space>
  );
}
