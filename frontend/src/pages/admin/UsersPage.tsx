import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  Form,
  Input,
  Modal,
  Select,
  Space,
  Switch,
  Table,
  Tag,
  Typography,
} from "antd";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createUser,
  listUsers,
  resetPassword,
  updateUser,
  type CreateUserInput,
} from "../../api/endpoints/users";
import type { User } from "../../types";

export default function UsersPage() {
  const qc = useQueryClient();
  const { message, modal } = AntApp.useApp();
  const [createOpen, setCreateOpen] = useState(false);
  const [form] = Form.useForm<CreateUserInput>();

  const { data: users, isLoading } = useQuery({ queryKey: ["users"], queryFn: listUsers });

  const invalidate = () => qc.invalidateQueries({ queryKey: ["users"] });

  const createMut = useMutation({
    mutationFn: createUser,
    onSuccess: () => {
      message.success("User created");
      setCreateOpen(false);
      form.resetFields();
      invalidate();
    },
    onError: () => message.error("Could not create user (username may already exist)"),
  });

  const toggleActiveMut = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      updateUser(id, { is_active }),
    onSuccess: invalidate,
    onError: () => message.error("Update failed"),
  });

  const roleMut = useMutation({
    mutationFn: ({ id, role }: { id: number; role: "admin" | "user" }) =>
      updateUser(id, { role }),
    onSuccess: invalidate,
    onError: () => message.error("Update failed"),
  });

  const resetMut = useMutation({
    mutationFn: resetPassword,
    onSuccess: (data) => {
      modal.success({
        title: "Temporary password",
        content: (
          <Space direction="vertical">
            <Typography.Text>Share this once — it won't be shown again:</Typography.Text>
            <Typography.Text code copyable>
              {data.temp_password}
            </Typography.Text>
          </Space>
        ),
      });
    },
    onError: () => message.error("Reset failed"),
  });

  const columns = [
    { title: "Username", dataIndex: "username" },
    { title: "Name", dataIndex: "full_name", render: (v: string) => v || "—" },
    { title: "Employee ID", dataIndex: "employee_id", render: (v: string) => v || "—" },
    { title: "Email", dataIndex: "email" },
    {
      title: "Role",
      dataIndex: "role",
      render: (role: "admin" | "user", row: User) => (
        <Select
          size="small"
          value={role}
          style={{ width: 110 }}
          onChange={(value) => roleMut.mutate({ id: row.id, role: value })}
          options={[
            { value: "admin", label: "admin" },
            { value: "user", label: "user" },
          ]}
        />
      ),
    },
    {
      title: "Active",
      dataIndex: "is_active",
      render: (active: boolean, row: User) => (
        <Switch
          checked={active}
          onChange={(checked) => toggleActiveMut.mutate({ id: row.id, is_active: checked })}
        />
      ),
    },
    {
      title: "Actions",
      render: (_: unknown, row: User) => (
        <Button size="small" onClick={() => resetMut.mutate(row.id)}>
          Reset password
        </Button>
      ),
    },
  ];

  return (
    <Card
      title="User management"
      extra={
        <Button type="primary" onClick={() => setCreateOpen(true)}>
          Add user
        </Button>
      }
    >
      <Table
        rowKey="id"
        loading={isLoading}
        columns={columns}
        dataSource={users}
        pagination={false}
      />

      <Modal
        title="Create user"
        open={createOpen}
        onCancel={() => setCreateOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={createMut.isPending}
        okText="Create"
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(v) => createMut.mutate(v)}
          initialValues={{ role: "user" }}
        >
          <Form.Item name="username" label="Username" rules={[{ required: true, min: 3 }]}>
            <Input />
          </Form.Item>
          <Form.Item name="email" label="Email" rules={[{ required: true, type: "email" }]}>
            <Input />
          </Form.Item>
          <Form.Item name="full_name" label="Full name">
            <Input />
          </Form.Item>
          <Form.Item name="employee_id" label="Employee ID">
            <Input />
          </Form.Item>
          <Form.Item name="password" label="Initial password" rules={[{ required: true, min: 8 }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item name="role" label="Role">
            <Select
              options={[
                { value: "user", label: "user (read-only)" },
                { value: "admin", label: "admin (full access)" },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}

// Role tag used by other pages; exported for reuse.
export function RoleTag({ role }: { role: "admin" | "user" }) {
  return <Tag color={role === "admin" ? "geekblue" : "default"}>{role}</Tag>;
}
