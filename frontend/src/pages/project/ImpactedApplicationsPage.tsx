import { useState } from "react";
import { App as AntApp, Button, Card, Form, Input, Modal, Popconfirm, Space, Table } from "antd";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { impactedApps } from "../../api/endpoints/sections";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import EmployeeContact from "../../components/EmployeeContact";
import SectionHeader from "../../components/SectionHeader";
import type { ImpactedApplication } from "../../types/sections";

export default function ImpactedApplicationsPage() {
  const { project } = useProjectContext();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<ImpactedApplication | null>(null);
  const [form] = Form.useForm();

  const { data } = useQuery({
    queryKey: ["impacted-apps", project.id],
    queryFn: () => impactedApps.list(project.id),
  });
  const invalidate = () => qc.invalidateQueries({ queryKey: ["impacted-apps", project.id] });

  const saveMut = useMutation({
    mutationFn: (values: Partial<ImpactedApplication>) =>
      editing
        ? impactedApps.update(project.id, editing.id, values)
        : impactedApps.create(project.id, values),
    onSuccess: () => {
      message.success("Saved");
      setOpen(false);
      invalidate();
    },
    onError: () => message.error("Save failed (SEAL ID must be unique per project)"),
  });

  const delMut = useMutation({
    mutationFn: (id: number) => impactedApps.remove(project.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
  });

  const openForm = (row: ImpactedApplication | null) => {
    setEditing(row);
    setOpen(true);
    setTimeout(() => (row ? form.setFieldsValue(row) : form.resetFields()), 0);
  };

  const ctx = { project_name: project.name, section: "Impacted Applications" };
  const columns = [
    { title: "Product", dataIndex: "product_name" },
    { title: "SEAL ID", dataIndex: "seal_id" },
    {
      title: "Product Owner",
      render: (_: unknown, r: ImpactedApplication) => (
        <EmployeeContact
          name={r.product_owner_name}
          employeeId={r.product_owner_employee_id}
          context={ctx}
        />
      ),
    },
    {
      title: "Tech Lead",
      render: (_: unknown, r: ImpactedApplication) => (
        <EmployeeContact name={r.tech_lead_name} employeeId={r.tech_lead_employee_id} context={ctx} />
      ),
    },
    {
      title: "Architect Lead",
      render: (_: unknown, r: ImpactedApplication) => (
        <EmployeeContact
          name={r.architect_lead_name}
          employeeId={r.architect_lead_employee_id}
          context={ctx}
        />
      ),
    },
    ...(isAdmin
      ? [
          {
            title: "Actions",
            render: (_: unknown, r: ImpactedApplication) => (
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
        title="Impacted Applications"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => openForm(null)}>
              Add application
            </Button>
          )
        }
      />
      <Card>
        <Table rowKey="id" size="small" columns={columns} dataSource={data} pagination={false} />
      </Card>

      <Modal
        title={editing ? "Edit application" : "Add impacted application"}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={saveMut.isPending}
        okText="Save"
        width={600}
      >
        <Form form={form} layout="vertical" onFinish={(v) => saveMut.mutate(v)}>
          <Form.Item name="product_name" label="Product name" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="seal_id" label="SEAL ID" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          {[
            ["Product Owner", "product_owner_name", "product_owner_employee_id"],
            ["Tech Lead", "tech_lead_name", "tech_lead_employee_id"],
            ["Architect Lead", "architect_lead_name", "architect_lead_employee_id"],
          ].map(([label, nameField, idField]) => (
            <div key={nameField} style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 12 }}>
              <Form.Item name={nameField} label={`${label} name`}>
                <Input />
              </Form.Item>
              <Form.Item name={idField} label="Employee ID">
                <Input />
              </Form.Item>
            </div>
          ))}
          <Form.Item name="notes" label="Notes">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
