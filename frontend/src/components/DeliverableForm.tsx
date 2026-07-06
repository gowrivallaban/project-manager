import { useEffect } from "react";
import { App as AntApp, Form, Input, InputNumber, Modal, Select } from "antd";
import { useMutation } from "@tanstack/react-query";
import {
  createDeliverable,
  updateDeliverable,
  type DeliverableInput,
} from "../api/endpoints/projects";
import { useConfig } from "../config/ConfigContext";
import type { Deliverable } from "../types/project";

interface Props {
  open: boolean;
  projectId: number;
  initial?: Deliverable | null;
  onClose: () => void;
  onSaved: () => void;
}

export default function DeliverableForm({ open, projectId, initial, onClose, onSaved }: Props) {
  const config = useConfig();
  const { message } = AntApp.useApp();
  const [form] = Form.useForm();

  useEffect(() => {
    if (!open) return;
    if (initial) form.setFieldsValue(initial);
    else form.resetFields();
  }, [open, initial, form]);

  const mut = useMutation({
    mutationFn: (values: Partial<DeliverableInput>) =>
      initial
        ? updateDeliverable(projectId, initial.id, values)
        : createDeliverable(projectId, values),
    onSuccess: () => {
      message.success("Saved");
      onClose();
      onSaved();
    },
    onError: () => message.error("Save failed"),
  });

  return (
    <Modal
      title={initial ? "Edit deliverable / epic" : "Add deliverable / epic"}
      open={open}
      onCancel={onClose}
      onOk={() => form.submit()}
      confirmLoading={mut.isPending}
      okText="Save"
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={(v) => mut.mutate(v)}
        initialValues={{ kind: "deliverable", status: config.epic_statuses[0]?.value }}
      >
        <Form.Item name="kind" label="Type" rules={[{ required: true }]}>
          <Select
            options={[
              { value: "deliverable", label: "Deliverable" },
              { value: "epic", label: "Epic" },
            ]}
          />
        </Form.Item>
        <Form.Item name="title" label="Title" rules={[{ required: true }]}>
          <Input />
        </Form.Item>
        <Form.Item name="description" label="Description">
          <Input.TextArea rows={2} />
        </Form.Item>
        <Form.Item name="jira_key" label="Jira key (enables live Jira progress)">
          <Input placeholder="e.g. PAY-101" />
        </Form.Item>
        <Form.Item name="status" label="Status" rules={[{ required: true }]}>
          <Select
            options={config.epic_statuses.map((s) => ({ value: s.value, label: s.label }))}
          />
        </Form.Item>
        <Form.Item
          name="percent_complete"
          label="% complete (manual override — leave blank to use status)"
        >
          <InputNumber min={0} max={100} style={{ width: "100%" }} />
        </Form.Item>
      </Form>
    </Modal>
  );
}
