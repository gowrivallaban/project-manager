import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  Descriptions,
  Popconfirm,
  Space,
  Table,
  Tag,
} from "antd";
import { EditOutlined } from "@ant-design/icons";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  deleteDeliverable,
  getProject,
  listDeliverables,
  updateProject,
} from "../../api/endpoints/projects";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import EmployeeContact from "../../components/EmployeeContact";
import ExternalLink from "../../components/ExternalLink";
import RagBadge from "../../components/RagBadge";
import SectionHeader from "../../components/SectionHeader";
import ProjectForm from "../../components/ProjectForm";
import DeliverableForm from "../../components/DeliverableForm";
import CompletionBar from "../../charts/CompletionBar";
import type { Deliverable, ProjectInput } from "../../types/project";

export default function OverviewPage() {
  const { project: initial } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [editOpen, setEditOpen] = useState(false);
  const [delivOpen, setDelivOpen] = useState(false);
  const [editingDeliv, setEditingDeliv] = useState<Deliverable | null>(null);

  // Re-fetch so edits reflect immediately (Outlet context can be stale).
  const { data: project = initial } = useQuery({
    queryKey: ["project", initial.id],
    queryFn: () => getProject(initial.id),
    initialData: initial,
  });
  const { data: deliverables } = useQuery({
    queryKey: ["deliverables", initial.id],
    queryFn: () => listDeliverables(initial.id),
  });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["project", initial.id] });
    qc.invalidateQueries({ queryKey: ["deliverables", initial.id] });
    qc.invalidateQueries({ queryKey: ["progress", initial.id] });
  };

  const editMut = useMutation({
    mutationFn: (v: ProjectInput) => updateProject(initial.id, v),
    onSuccess: () => {
      message.success("Project updated");
      setEditOpen(false);
      invalidate();
    },
    onError: () => message.error("Update failed"),
  });

  const delDelivMut = useMutation({
    mutationFn: (id: number) => deleteDeliverable(initial.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
    onError: () => message.error("Delete failed"),
  });

  const statusLabel = (value: string) =>
    config.epic_statuses.find((s) => s.value === value)?.label ?? value;

  const columns = [
    {
      title: "Type",
      dataIndex: "kind",
      render: (k: string) => <Tag color={k === "epic" ? "purple" : "blue"}>{k}</Tag>,
    },
    { title: "Title", dataIndex: "title" },
    {
      title: "Jira",
      dataIndex: "jira_key",
      render: (key: string) =>
        key ? (
          <ExternalLink href={config.jira.browse_url_template.replace("{key}", key)}>
            {key}
          </ExternalLink>
        ) : (
          "—"
        ),
    },
    { title: "Status", dataIndex: "status", render: statusLabel },
    {
      title: "% override",
      dataIndex: "percent_complete",
      render: (v: number | null) => (v == null ? "—" : `${v}%`),
    },
    ...(isAdmin
      ? [
          {
            title: "Actions",
            render: (_: unknown, row: Deliverable) => (
              <Space>
                <Button
                  size="small"
                  onClick={() => {
                    setEditingDeliv(row);
                    setDelivOpen(true);
                  }}
                >
                  Edit
                </Button>
                <Popconfirm
                  title="Remove this item?"
                  onConfirm={() => delDelivMut.mutate(row.id)}
                >
                  <Button size="small" danger>
                    Delete
                  </Button>
                </Popconfirm>
              </Space>
            ),
          },
        ]
      : []),
  ];

  return (
    <div>
      <SectionHeader
        title="Overview"
        extra={
          isAdmin && (
            <Button icon={<EditOutlined />} onClick={() => setEditOpen(true)}>
              Edit project
            </Button>
          )
        }
      />

      <Card style={{ marginBottom: 16 }}>
        <Descriptions column={2} bordered size="small">
          <Descriptions.Item label="Name">{project.name}</Descriptions.Item>
          <Descriptions.Item label="RAG status">
            <RagBadge value={project.rag_status} />
          </Descriptions.Item>
          <Descriptions.Item label="Start date">{project.start_date || "—"}</Descriptions.Item>
          <Descriptions.Item label="Go-live date">
            {project.go_live_date || "—"}
          </Descriptions.Item>
          <Descriptions.Item label="Description" span={2}>
            {project.description || "—"}
          </Descriptions.Item>
          <Descriptions.Item label="PM">
            <EmployeeContact
              name={project.pm_name}
              employeeId={project.pm_employee_id}
              templateKey="project_contact"
              context={{ project_name: project.name, section: "Overview" }}
            />
          </Descriptions.Item>
          <Descriptions.Item label="TPM">
            <EmployeeContact
              name={project.tpm_name}
              employeeId={project.tpm_employee_id}
              templateKey="project_contact"
              context={{ project_name: project.name, section: "Overview" }}
            />
          </Descriptions.Item>
          <Descriptions.Item label="Tech Lead">
            <EmployeeContact
              name={project.tech_lead_name}
              employeeId={project.tech_lead_employee_id}
              templateKey="project_contact"
              context={{ project_name: project.name, section: "Overview" }}
            />
          </Descriptions.Item>
          <Descriptions.Item label="Testing Lead">
            <EmployeeContact
              name={project.testing_lead_name}
              employeeId={project.testing_lead_employee_id}
              templateKey="project_contact"
              context={{ project_name: project.name, section: "Overview" }}
            />
          </Descriptions.Item>
          {project.jira_initiatives.length > 0 && (
            <Descriptions.Item label="Jira initiatives" span={2}>
              <Space wrap>
                {project.jira_initiatives.map((i) => (
                  <ExternalLink key={i.key} href={i.url}>
                    <Tag color="geekblue">{i.key}</Tag>
                  </ExternalLink>
                ))}
              </Space>
            </Descriptions.Item>
          )}
        </Descriptions>
      </Card>

      <Card title="Work completion" style={{ marginBottom: 16 }}>
        <CompletionBar projectId={initial.id} />
      </Card>

      <Card
        title="Deliverables & Epics"
        extra={
          isAdmin && (
            <Button
              type="primary"
              onClick={() => {
                setEditingDeliv(null);
                setDelivOpen(true);
              }}
            >
              Add item
            </Button>
          )
        }
      >
        <Table
          rowKey="id"
          size="small"
          columns={columns}
          dataSource={deliverables}
          pagination={false}
        />
      </Card>

      <ProjectForm
        open={editOpen}
        initial={project}
        submitting={editMut.isPending}
        onCancel={() => setEditOpen(false)}
        onSubmit={(v) => editMut.mutate(v)}
      />
      <DeliverableForm
        open={delivOpen}
        projectId={initial.id}
        initial={editingDeliv}
        onClose={() => setDelivOpen(false)}
        onSaved={invalidate}
      />
    </div>
  );
}
