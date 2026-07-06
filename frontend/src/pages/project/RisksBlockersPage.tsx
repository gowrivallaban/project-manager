import { useState } from "react";
import {
  App as AntApp,
  Alert,
  Button,
  Card,
  DatePicker,
  Form,
  Input,
  List,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
} from "antd";
import { WarningOutlined } from "@ant-design/icons";
import dayjs from "dayjs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { impactedApps, meetings, risks } from "../../api/endpoints/sections";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import EmployeeContact from "../../components/EmployeeContact";
import SectionHeader from "../../components/SectionHeader";
import type { Risk } from "../../types/sections";

export default function RisksBlockersPage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Risk | null>(null);
  const [form] = Form.useForm();

  const { data: riskList } = useQuery({
    queryKey: ["risks", project.id],
    queryFn: () => risks.list(project.id),
  });
  const { data: apps } = useQuery({
    queryKey: ["impacted-apps", project.id],
    queryFn: () => impactedApps.list(project.id),
  });
  const { data: overdue } = useQuery({
    queryKey: ["overdue-items", project.id],
    queryFn: () => meetings.overdueItems(project.id),
  });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["risks", project.id] });

  const saveMut = useMutation({
    mutationFn: (values: Record<string, unknown>) => {
      const body = {
        ...values,
        due_date: values.due_date ? (values.due_date as dayjs.Dayjs).format("YYYY-MM-DD") : null,
      };
      return editing ? risks.update(project.id, editing.id, body) : risks.create(project.id, body);
    },
    onSuccess: () => {
      message.success("Saved");
      setOpen(false);
      invalidate();
    },
    onError: () => message.error("Save failed"),
  });

  const delMut = useMutation({
    mutationFn: (id: number) => risks.remove(project.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
  });

  const openForm = (row: Risk | null) => {
    setEditing(row);
    setOpen(true);
    setTimeout(() => {
      if (row) {
        form.setFieldsValue({
          ...row,
          due_date: row.due_date ? dayjs(row.due_date) : null,
          impacted_application_ids: row.impacted_applications.map((a) => a.id),
        });
      } else form.resetFields();
    }, 0);
  };

  const columns = [
    { title: "Kind", dataIndex: "kind", render: (k: string) => <Tag>{k}</Tag> },
    { title: "Title", dataIndex: "title" },
    {
      title: "Severity",
      dataIndex: "severity",
      render: (s: string) =>
        s ? <Tag color={s === "critical" || s === "high" ? "red" : "default"}>{s}</Tag> : "—",
    },
    { title: "Status", dataIndex: "status", render: (s: string) => <Tag>{s}</Tag> },
    { title: "Due", dataIndex: "due_date", render: (d: string) => d || "—" },
    {
      title: "Assignee",
      render: (_: unknown, r: Risk) => (
        <EmployeeContact
          name={r.assigned_to_name}
          employeeId={r.assigned_to_employee_id}
          templateKey="risk"
          context={{
            project_name: project.name,
            item_title: r.title,
            due_date: r.due_date || "",
            status: r.status,
          }}
        />
      ),
    },
    {
      title: "Impacted apps",
      render: (_: unknown, r: Risk) => (
        <Space wrap>
          {r.impacted_applications.map((a) => (
            <Tag key={a.id} color="blue">
              {a.seal_id}
            </Tag>
          ))}
        </Space>
      ),
    },
    ...(isAdmin
      ? [
          {
            title: "Actions",
            render: (_: unknown, r: Risk) => (
              <Space>
                <Button size="small" onClick={() => openForm(r)}>
                  Edit
                </Button>
                <Popconfirm title="Remove?" onConfirm={() => delMut.mutate(r.id)}>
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
        title="Risks & Blockers"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => openForm(null)}>
              Add risk / blocker
            </Button>
          )
        }
      />

      {!!overdue?.length && (
        <Alert
          type="warning"
          showIcon
          icon={<WarningOutlined />}
          style={{ marginBottom: 16 }}
          message={`${overdue.length} overdue meeting action item(s)`}
          description={
            <List
              size="small"
              dataSource={overdue}
              renderItem={(it) => (
                <List.Item>
                  <Space split="·">
                    <span>{it.description}</span>
                    <span style={{ color: "#999" }}>{it.meeting_title}</span>
                    <Tag color="red">due {it.due_date}</Tag>
                    <EmployeeContact
                      name={it.owner_name}
                      employeeId={it.owner_employee_id}
                      templateKey="action_item"
                      context={{
                        project_name: project.name,
                        item_title: it.description,
                        due_date: it.due_date || "",
                      }}
                    />
                  </Space>
                </List.Item>
              )}
            />
          }
        />
      )}

      <Card>
        <Table rowKey="id" size="small" columns={columns} dataSource={riskList} pagination={false} />
      </Card>

      <Modal
        title={editing ? "Edit risk / blocker" : "Add risk / blocker"}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={saveMut.isPending}
        okText="Save"
        width={620}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(v) => saveMut.mutate(v)}
          initialValues={{ kind: config.risk_kinds[0], status: config.risk_statuses[0] }}
        >
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <Form.Item name="kind" label="Kind" rules={[{ required: true }]}>
              <Select options={config.risk_kinds.map((k) => ({ value: k, label: k }))} />
            </Form.Item>
            <Form.Item name="severity" label="Severity">
              <Select
                allowClear
                options={config.risk_severities.map((s) => ({ value: s, label: s }))}
              />
            </Form.Item>
          </div>
          <Form.Item name="title" label="Title" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="details" label="Details">
            <Input.TextArea rows={3} />
          </Form.Item>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <Form.Item name="status" label="Status" rules={[{ required: true }]}>
              <Select options={config.risk_statuses.map((s) => ({ value: s, label: s }))} />
            </Form.Item>
            <Form.Item name="due_date" label="Due date">
              <DatePicker style={{ width: "100%" }} />
            </Form.Item>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 12 }}>
            <Form.Item name="assigned_to_name" label="Assigned to">
              <Input />
            </Form.Item>
            <Form.Item name="assigned_to_employee_id" label="Employee ID">
              <Input />
            </Form.Item>
          </div>
          <Form.Item name="impacted_application_ids" label="Impacted applications">
            <Select
              mode="multiple"
              placeholder="Link to impacted applications"
              options={(apps || []).map((a) => ({ value: a.id, label: `${a.product_name} (${a.seal_id})` }))}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
