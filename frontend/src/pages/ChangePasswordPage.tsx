import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Alert, Button, Card, Form, Input, Typography } from "antd";
import { changePassword } from "../api/endpoints/auth";
import { useAuth } from "../auth/AuthContext";

export default function ChangePasswordPage() {
  const { refreshUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const onFinish = async (values: { current_password: string; new_password: string }) => {
    setSubmitting(true);
    setError(null);
    try {
      await changePassword(values.current_password, values.new_password);
      await refreshUser();
      navigate("/", { replace: true });
    } catch {
      setError("Could not change password. Check your current password.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div style={{ display: "flex", justifyContent: "center", paddingTop: 100 }}>
      <Card style={{ width: 420 }}>
        <Typography.Title level={4} style={{ marginTop: 0 }}>
          Set a new password
        </Typography.Title>
        <Typography.Paragraph type="secondary">
          Your password was reset by an administrator. Choose a new one to continue.
        </Typography.Paragraph>
        {error && <Alert type="error" message={error} style={{ marginBottom: 16 }} />}
        <Form layout="vertical" onFinish={onFinish} requiredMark={false}>
          <Form.Item
            name="current_password"
            label="Current (temporary) password"
            rules={[{ required: true }]}
          >
            <Input.Password size="large" />
          </Form.Item>
          <Form.Item
            name="new_password"
            label="New password"
            rules={[{ required: true, min: 8, message: "At least 8 characters" }]}
          >
            <Input.Password size="large" />
          </Form.Item>
          <Button type="primary" htmlType="submit" block size="large" loading={submitting}>
            Update password
          </Button>
        </Form>
      </Card>
    </div>
  );
}
