import { useEffect } from "react";
import { DatePicker, Form, Input, Modal, Select } from "antd";
import dayjs from "dayjs";
import { useConfig } from "../config/ConfigContext";
import type { Project, ProjectInput } from "../types/project";

interface Props {
  open: boolean;
  initial?: Project | null;
  submitting?: boolean;
  onCancel: () => void;
  onSubmit: (values: ProjectInput) => void;
}

/** Create/edit form for the core project fields (requirement 3). */
export default function ProjectForm({ open, initial, submitting, onCancel, onSubmit }: Props) {
  const config = useConfig();
  const [form] = Form.useForm();

  useEffect(() => {
    if (!open) return;
    if (initial) {
      form.setFieldsValue({
        ...initial,
        start_date: initial.start_date ? dayjs(initial.start_date) : null,
        go_live_date: initial.go_live_date ? dayjs(initial.go_live_date) : null,
      });
    } else {
      form.resetFields();
    }
  }, [open, initial, form]);

  const handleFinish = (values: Record<string, unknown>) => {
    const { start_date, go_live_date, ...rest } = values;
    const payload: ProjectInput = {
      ...(rest as unknown as ProjectInput),
      start_date: start_date ? (start_date as dayjs.Dayjs).format("YYYY-MM-DD") : null,
      go_live_date: go_live_date ? (go_live_date as dayjs.Dayjs).format("YYYY-MM-DD") : null,
    };
    onSubmit(payload);
  };

  return (
    <Modal
      title={initial ? "Edit project" : "New project"}
      open={open}
      onCancel={onCancel}
      onOk={() => form.submit()}
      confirmLoading={submitting}
      width={640}
      okText="Save"
    >
      <Form
        form={form}
        layout="vertical"
        onFinish={handleFinish}
        initialValues={{ rag_status: config.rag_statuses.at(-1)?.value }}
      >
        <Form.Item name="name" label="Project name" rules={[{ required: true }]}>
          <Input />
        </Form.Item>
        <Form.Item name="description" label="Description">
          <Input.TextArea rows={2} />
        </Form.Item>
        <Form.Item name="rag_status" label="RAG status" rules={[{ required: true }]}>
          <Select
            options={config.rag_statuses.map((r) => ({ value: r.value, label: r.label }))}
          />
        </Form.Item>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
          <Form.Item name="start_date" label="Start date">
            <DatePicker style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="go_live_date" label="Go-live date">
            <DatePicker style={{ width: "100%" }} />
          </Form.Item>
        </div>

        <ContactPair form="PM" nameField="pm_name" idField="pm_employee_id" />
        <ContactPair form="TPM" nameField="tpm_name" idField="tpm_employee_id" />
        <ContactPair form="Tech Lead" nameField="tech_lead_name" idField="tech_lead_employee_id" />
        <ContactPair
          form="Testing Lead"
          nameField="testing_lead_name"
          idField="testing_lead_employee_id"
        />
      </Form>
    </Modal>
  );
}

function ContactPair({
  form,
  nameField,
  idField,
}: {
  form: string;
  nameField: string;
  idField: string;
}) {
  return (
    <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: 12 }}>
      <Form.Item name={nameField} label={`${form} name`}>
        <Input />
      </Form.Item>
      <Form.Item name={idField} label="Employee ID">
        <Input />
      </Form.Item>
    </div>
  );
}
