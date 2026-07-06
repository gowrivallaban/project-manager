import { useState } from "react";
import { Card, Select, Space, Table, Tag, Typography } from "antd";
import { useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { auditLog } from "../../api/endpoints/reports";
import { useProjectContext } from "../../layouts/useProjectContext";
import SectionHeader from "../../components/SectionHeader";
import ExportButtons from "../../components/ExportButtons";
import type { AuditEntry } from "../../types/reports";

const ACTION_COLOR: Record<string, string> = {
  create: "green",
  update: "blue",
  delete: "red",
};

/** Render the compact diff/snapshot stored in audit_log.changes. */
function ChangeCell({ changes }: { changes: Record<string, unknown> }) {
  if (changes && typeof changes === "object" && "snapshot" in changes) {
    const snap = changes.snapshot as Record<string, unknown>;
    return (
      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
        {Object.entries(snap)
          .filter(([, v]) => v !== null && v !== "")
          .map(([k, v]) => `${k}: ${v}`)
          .join(" · ")}
      </Typography.Text>
    );
  }
  // Field diffs: {field: {old, new}}
  return (
    <div style={{ fontSize: 12 }}>
      {Object.entries(changes || {}).map(([field, delta]) => {
        const d = delta as { old?: unknown; new?: unknown };
        return (
          <div key={field}>
            <b>{field}</b>: <span style={{ color: "#999" }}>{String(d.old ?? "—")}</span> →{" "}
            <span>{String(d.new ?? "—")}</span>
          </div>
        );
      })}
    </div>
  );
}

export default function AuditTrailPage() {
  const { project } = useProjectContext();
  const [entityType, setEntityType] = useState<string | undefined>();

  const { data, isLoading } = useQuery({
    queryKey: ["audit", project.id, entityType],
    queryFn: () => auditLog(project.id, { entity_type: entityType, limit: 500 }),
  });

  return (
    <div>
      <SectionHeader
        title="Change History"
        extra={
          <Space>
            <Select
              allowClear
              placeholder="Filter by entity"
              style={{ width: 180 }}
              value={entityType}
              onChange={setEntityType}
              options={["project", "deliverable", "impacted_application", "meeting", "risk", "milestone", "status_update", "solution_intent", "attachment"].map((t) => ({
                value: t,
                label: t.replace(/_/g, " "),
              }))}
            />
            <ExportButtons projectId={project.id} section="audit" />
          </Space>
        }
      />
      <Card>
        <Table<AuditEntry>
          rowKey="id"
          loading={isLoading}
          dataSource={data}
          size="small"
          pagination={{ pageSize: 25, showSizeChanger: true }}
          columns={[
            {
              title: "When",
              dataIndex: "created_at",
              width: 160,
              render: (d: string) => dayjs(d).format("MMM D, YYYY HH:mm"),
              defaultSortOrder: "descend",
              sorter: (a, b) => a.created_at.localeCompare(b.created_at),
            },
            {
              title: "Action",
              dataIndex: "action",
              width: 90,
              render: (a: string) => <Tag color={ACTION_COLOR[a] || "default"}>{a}</Tag>,
            },
            {
              title: "Entity",
              width: 200,
              render: (_, r) => (
                <span>
                  <Tag>{r.entity_type.replace(/_/g, " ")}</Tag>
                  {r.entity_label}
                </span>
              ),
            },
            {
              title: "Actor",
              dataIndex: "actor_username",
              width: 120,
              render: (u: string, r) => (
                <span>
                  {u}
                  {r.via_ai && (
                    <Tag color="purple" style={{ marginLeft: 6 }}>
                      AI
                    </Tag>
                  )}
                </span>
              ),
            },
            {
              title: "Changes",
              render: (_, r) => <ChangeCell changes={r.changes} />,
            },
          ]}
        />
      </Card>
    </div>
  );
}
