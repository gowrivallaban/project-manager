import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  DatePicker,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
  TimePicker,
} from "antd";
import dayjs from "dayjs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { meetings } from "../../api/endpoints/sections";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import EmployeeContact from "../../components/EmployeeContact";
import ExternalLink from "../../components/ExternalLink";
import SectionHeader from "../../components/SectionHeader";
import type { ActionItem, Meeting } from "../../types/sections";

const TIME_FMT = "HH:mm";

export default function MeetingsPage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Meeting | null>(null);
  const [itemModal, setItemModal] = useState<{ meeting: Meeting } | null>(null);
  const [form] = Form.useForm();
  const [itemForm] = Form.useForm();

  const { data } = useQuery({
    queryKey: ["meetings", project.id],
    queryFn: () => meetings.list(project.id),
  });
  const invalidate = () => qc.invalidateQueries({ queryKey: ["meetings", project.id] });

  const saveMut = useMutation({
    mutationFn: (values: Record<string, unknown>) => {
      const body = {
        ...values,
        start_time: (values.time as dayjs.Dayjs[])[0].format("HH:mm:ss"),
        end_time: (values.time as dayjs.Dayjs[])[1].format("HH:mm:ss"),
      };
      delete (body as Record<string, unknown>).time;
      return editing
        ? meetings.update(project.id, editing.id, body)
        : meetings.create(project.id, body);
    },
    onSuccess: () => {
      message.success("Saved");
      setOpen(false);
      invalidate();
    },
    onError: () => message.error("Save failed (end time must be after start)"),
  });

  const delMut = useMutation({
    mutationFn: (id: number) => meetings.remove(project.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
  });

  const itemMut = useMutation({
    mutationFn: (values: Record<string, unknown>) => {
      const body = {
        ...values,
        due_date: values.due_date ? (values.due_date as dayjs.Dayjs).format("YYYY-MM-DD") : null,
      };
      return meetings.createItem(project.id, itemModal!.meeting.id, body);
    },
    onSuccess: () => {
      message.success("Action item added");
      setItemModal(null);
      itemForm.resetFields();
      invalidate();
    },
  });

  const delItemMut = useMutation({
    mutationFn: ({ mid, id }: { mid: number; id: number }) =>
      meetings.removeItem(project.id, mid, id),
    onSuccess: invalidate,
  });

  const openForm = (row: Meeting | null) => {
    setEditing(row);
    setOpen(true);
    setTimeout(() => {
      if (row) {
        form.setFieldsValue({
          ...row,
          time: [dayjs(row.start_time, "HH:mm:ss"), dayjs(row.end_time, "HH:mm:ss")],
        });
      } else form.resetFields();
    }, 0);
  };

  const columns = [
    { title: "Meeting", dataIndex: "title" },
    { title: "Frequency", dataIndex: "frequency", render: (f: string) => <Tag>{f}</Tag> },
    {
      title: "Time",
      render: (_: unknown, r: Meeting) => `${r.start_time.slice(0, 5)}–${r.end_time.slice(0, 5)}`,
    },
    { title: "Duration", dataIndex: "duration_minutes", render: (m: number) => `${m} min` },
    {
      title: "Link",
      render: (_: unknown, r: Meeting) =>
        r.meeting_link ? <ExternalLink href={r.meeting_link}>Join</ExternalLink> : "—",
    },
    ...(isAdmin
      ? [
          {
            title: "Actions",
            render: (_: unknown, r: Meeting) => (
              <Space>
                <Button size="small" onClick={() => setItemModal({ meeting: r })}>
                  + Action
                </Button>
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

  const expanded = (m: Meeting) =>
    m.action_items.length ? (
      <Table
        rowKey="id"
        size="small"
        pagination={false}
        dataSource={m.action_items}
        columns={[
          { title: "Action item", dataIndex: "description" },
          {
            title: "Owner",
            render: (_: unknown, it: ActionItem) => (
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
            ),
          },
          { title: "Due", dataIndex: "due_date", render: (d: string) => d || "—" },
          { title: "Status", dataIndex: "status", render: (s: string) => <Tag>{s}</Tag> },
          ...(isAdmin
            ? [
                {
                  title: "",
                  render: (_: unknown, it: ActionItem) => (
                    <Popconfirm
                      title="Remove item?"
                      onConfirm={() => delItemMut.mutate({ mid: m.id, id: it.id })}
                    >
                      <Button size="small" danger type="text">
                        Delete
                      </Button>
                    </Popconfirm>
                  ),
                },
              ]
            : []),
        ]}
      />
    ) : (
      <span style={{ color: "#999" }}>No action items.</span>
    );

  return (
    <div>
      <SectionHeader
        title="Project Meetings"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => openForm(null)}>
              Add meeting
            </Button>
          )
        }
      />
      <Card>
        <Table
          rowKey="id"
          size="small"
          columns={columns}
          dataSource={data}
          pagination={false}
          expandable={{ expandedRowRender: expanded }}
        />
      </Card>

      <Modal
        title={editing ? "Edit meeting" : "Add meeting"}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={saveMut.isPending}
        okText="Save"
      >
        <Form form={form} layout="vertical" onFinish={(v) => saveMut.mutate(v)}>
          <Form.Item name="title" label="Short description" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="frequency" label="Frequency" rules={[{ required: true }]}>
            <Select options={config.meeting_frequencies.map((f) => ({ value: f, label: f }))} />
          </Form.Item>
          <Form.Item name="time" label="From – To" rules={[{ required: true }]}>
            <TimePicker.RangePicker format={TIME_FMT} minuteStep={5} style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="meeting_link" label="Meeting link">
            <Input placeholder="https://..." />
          </Form.Item>
          <Form.Item name="notes" label="Notes">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={`Add action item — ${itemModal?.meeting.title ?? ""}`}
        open={!!itemModal}
        onCancel={() => setItemModal(null)}
        onOk={() => itemForm.submit()}
        confirmLoading={itemMut.isPending}
        okText="Add"
      >
        <Form
          form={itemForm}
          layout="vertical"
          onFinish={(v) => itemMut.mutate(v)}
          initialValues={{ status: config.action_item_statuses[0] }}
        >
          <Form.Item name="description" label="Description" rules={[{ required: true }]}>
            <Input.TextArea rows={2} />
          </Form.Item>
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 12 }}>
            <Form.Item name="owner_name" label="Owner">
              <Input />
            </Form.Item>
            <Form.Item name="owner_employee_id" label="Employee ID">
              <Input />
            </Form.Item>
          </div>
          <Form.Item name="due_date" label="Due date">
            <DatePicker style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="status" label="Status" rules={[{ required: true }]}>
            <Select
              options={config.action_item_statuses.map((s) => ({ value: s, label: s }))}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
