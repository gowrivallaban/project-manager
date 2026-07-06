import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  DatePicker,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
} from "antd";
import dayjs from "dayjs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { milestones } from "../../api/endpoints/sections";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import GanttTimeline from "../../charts/GanttTimeline";
import SectionHeader from "../../components/SectionHeader";
import type { Milestone } from "../../types/sections";

export default function MilestonesPage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Milestone | null>(null);
  const [form] = Form.useForm();

  const { data } = useQuery({
    queryKey: ["milestones", project.id],
    queryFn: () => milestones.list(project.id),
  });
  const invalidate = () => qc.invalidateQueries({ queryKey: ["milestones", project.id] });

  const saveMut = useMutation({
    mutationFn: (values: Record<string, unknown>) => {
      const body = {
        ...values,
        start_date: values.start_date
          ? (values.start_date as dayjs.Dayjs).format("YYYY-MM-DD")
          : null,
        due_date: (values.due_date as dayjs.Dayjs).format("YYYY-MM-DD"),
      };
      return editing
        ? milestones.update(project.id, editing.id, body)
        : milestones.create(project.id, body);
    },
    onSuccess: () => {
      message.success("Saved");
      setOpen(false);
      invalidate();
    },
    onError: () => message.error("Save failed"),
  });

  const delMut = useMutation({
    mutationFn: (id: number) => milestones.remove(project.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
  });

  const openForm = (row: Milestone | null) => {
    setEditing(row);
    setOpen(true);
    setTimeout(() => {
      if (row) {
        form.setFieldsValue({
          ...row,
          start_date: row.start_date ? dayjs(row.start_date) : null,
          due_date: dayjs(row.due_date),
        });
      } else form.resetFields();
    }, 0);
  };

  const columns = [
    { title: "Milestone", dataIndex: "title" },
    { title: "Start", dataIndex: "start_date", render: (d: string) => d || "—" },
    { title: "Due", dataIndex: "due_date" },
    { title: "Status", dataIndex: "status", render: (s: string) => <Tag>{s}</Tag> },
    ...(isAdmin
      ? [
          {
            title: "Actions",
            render: (_: unknown, r: Milestone) => (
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
        title="Milestones"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => openForm(null)}>
              Add milestone
            </Button>
          )
        }
      />
      <Card title="Timeline" style={{ marginBottom: 16 }}>
        <GanttTimeline milestones={data || []} />
      </Card>
      <Card>
        <Table rowKey="id" size="small" columns={columns} dataSource={data} pagination={false} />
      </Card>

      <Modal
        title={editing ? "Edit milestone" : "Add milestone"}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={saveMut.isPending}
        okText="Save"
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(v) => saveMut.mutate(v)}
          initialValues={{ status: config.milestone_statuses[0], sort_order: 0 }}
        >
          <Form.Item name="title" label="Title" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input.TextArea rows={2} />
          </Form.Item>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <Form.Item name="start_date" label="Start date (optional)">
              <DatePicker style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="due_date" label="Due date" rules={[{ required: true }]}>
              <DatePicker style={{ width: "100%" }} />
            </Form.Item>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            <Form.Item name="status" label="Status" rules={[{ required: true }]}>
              <Select
                options={config.milestone_statuses.map((s) => ({ value: s, label: s }))}
              />
            </Form.Item>
            <Form.Item name="sort_order" label="Sort order">
              <InputNumber style={{ width: "100%" }} />
            </Form.Item>
          </div>
        </Form>
      </Modal>
    </div>
  );
}
