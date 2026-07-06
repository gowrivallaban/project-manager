import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  Descriptions,
  Empty,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Tag,
  Upload,
} from "antd";
import { PaperClipOutlined, UploadOutlined } from "@ant-design/icons";
import type { UploadFile } from "antd";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { impactedApps } from "../../api/endpoints/sections";
import {
  openAttachment,
  solutionIntents,
  type SolutionIntent,
} from "../../api/endpoints/solutionIntents";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import ExternalLink from "../../components/ExternalLink";
import SectionHeader from "../../components/SectionHeader";

export default function SolutionIntentsPage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [uploadFor, setUploadFor] = useState<SolutionIntent | null>(null);
  const [uploadLevel, setUploadLevel] = useState(config.diagram_levels[0]?.value);
  const [pending, setPending] = useState<UploadFile | null>(null);
  const [form] = Form.useForm();

  const { data: intents } = useQuery({
    queryKey: ["solution-intents", project.id],
    queryFn: () => solutionIntents.list(project.id),
  });
  const { data: apps } = useQuery({
    queryKey: ["impacted-apps", project.id],
    queryFn: () => impactedApps.list(project.id),
  });
  const invalidate = () => qc.invalidateQueries({ queryKey: ["solution-intents", project.id] });

  const appName = (id: number) => {
    const a = apps?.find((x) => x.id === id);
    return a ? `${a.product_name} (${a.seal_id})` : `App #${id}`;
  };

  const createMut = useMutation({
    mutationFn: (values: Record<string, unknown>) => {
      const toLinks = (raw?: string) =>
        (raw || "")
          .split("\n")
          .map((l) => l.trim())
          .filter(Boolean)
          .map((line) => {
            const [label, url] = line.split("|").map((s) => s.trim());
            return { label: label || url, url: url || label };
          });
      const toList = (raw?: string) =>
        (raw || "").split("\n").map((s) => s.trim()).filter(Boolean);
      return solutionIntents.create(project.id, {
        impacted_application_id: values.impacted_application_id as number,
        version: (values.version as string) || "1.0",
        notes: values.notes as string,
        api_spec_links: toLinks(values.api_spec_links as string),
        kafka_spec_links: toLinks(values.kafka_spec_links as string),
        api_names: toList(values.api_names as string),
        kafka_event_names: toList(values.kafka_event_names as string),
      });
    },
    onSuccess: () => {
      message.success("Solution intent created");
      setOpen(false);
      form.resetFields();
      invalidate();
    },
    onError: () => message.error("Create failed (version must be unique per app)"),
  });

  const delMut = useMutation({
    mutationFn: (id: number) => solutionIntents.remove(project.id, id),
    onSuccess: () => {
      message.success("Removed");
      invalidate();
    },
  });

  const uploadMut = useMutation({
    mutationFn: () =>
      solutionIntents.uploadAttachment(
        project.id,
        uploadFor!.id,
        pending!.originFileObj as File,
        uploadLevel,
      ),
    onSuccess: () => {
      message.success("Diagram uploaded");
      setUploadFor(null);
      setPending(null);
      invalidate();
    },
    onError: () => message.error("Upload failed (check file type / size)"),
  });

  const delAttMut = useMutation({
    mutationFn: (id: number) => solutionIntents.removeAttachment(id),
    onSuccess: () => {
      message.success("Attachment removed");
      invalidate();
    },
  });

  return (
    <div>
      <SectionHeader
        title="Solution Intents"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => setOpen(true)}>
              Add solution intent
            </Button>
          )
        }
      />

      {!intents?.length ? (
        <Empty description="No solution intents yet" />
      ) : (
        <Space direction="vertical" style={{ width: "100%" }} size={16}>
          {intents.map((si) => (
            <Card
              key={si.id}
              title={
                <Space>
                  {appName(si.impacted_application_id)}
                  <Tag color="geekblue">v{si.version}</Tag>
                </Space>
              }
              extra={
                isAdmin && (
                  <Space>
                    <Button
                      size="small"
                      icon={<UploadOutlined />}
                      onClick={() => setUploadFor(si)}
                    >
                      Upload diagram
                    </Button>
                    <Popconfirm title="Remove intent?" onConfirm={() => delMut.mutate(si.id)}>
                      <Button size="small" danger>
                        Delete
                      </Button>
                    </Popconfirm>
                  </Space>
                )
              }
            >
              <Descriptions column={1} size="small" bordered>
                <Descriptions.Item label="C1–C4 diagrams">
                  {si.attachments.length ? (
                    <Space wrap>
                      {si.attachments.map((a) => (
                        <Tag key={a.id} color="blue" style={{ cursor: "pointer" }}>
                          <a onClick={() => openAttachment(a.id)}>
                            <PaperClipOutlined /> {a.diagram_level}: {a.original_filename}
                          </a>
                          {isAdmin && (
                            <Popconfirm
                              title="Delete file?"
                              onConfirm={() => delAttMut.mutate(a.id)}
                            >
                              <a style={{ marginLeft: 6 }}>✕</a>
                            </Popconfirm>
                          )}
                        </Tag>
                      ))}
                    </Space>
                  ) : (
                    "—"
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="API spec links">
                  {si.api_spec_links.length ? (
                    <Space direction="vertical">
                      {si.api_spec_links.map((l, i) => (
                        <ExternalLink key={i} href={l.url}>
                          {l.label}
                        </ExternalLink>
                      ))}
                    </Space>
                  ) : (
                    "—"
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="Kafka spec links">
                  {si.kafka_spec_links.length ? (
                    <Space direction="vertical">
                      {si.kafka_spec_links.map((l, i) => (
                        <ExternalLink key={i} href={l.url}>
                          {l.label}
                        </ExternalLink>
                      ))}
                    </Space>
                  ) : (
                    "—"
                  )}
                </Descriptions.Item>
                <Descriptions.Item label="API names">
                  {si.api_names.length ? si.api_names.join(", ") : "—"}
                </Descriptions.Item>
                <Descriptions.Item label="Kafka event names">
                  {si.kafka_event_names.length ? si.kafka_event_names.join(", ") : "—"}
                </Descriptions.Item>
                {si.notes && <Descriptions.Item label="Notes">{si.notes}</Descriptions.Item>}
              </Descriptions>
            </Card>
          ))}
        </Space>
      )}

      {/* Create intent */}
      <Modal
        title="Add solution intent"
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={createMut.isPending}
        okText="Create"
        width={640}
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={(v) => createMut.mutate(v)}
          initialValues={{ version: "1.0" }}
        >
          <Form.Item
            name="impacted_application_id"
            label="Impacted application"
            rules={[{ required: true }]}
          >
            <Select
              placeholder="Select an application"
              options={(apps || []).map((a) => ({
                value: a.id,
                label: `${a.product_name} (${a.seal_id})`,
              }))}
            />
          </Form.Item>
          <Form.Item name="version" label="Version">
            <Input placeholder="1.0" />
          </Form.Item>
          <Form.Item
            name="api_spec_links"
            label="API spec links (one per line, 'Label | https://url')"
          >
            <Input.TextArea rows={2} placeholder="Ledger API | https://specs/ledger" />
          </Form.Item>
          <Form.Item
            name="kafka_spec_links"
            label="Kafka spec links (one per line, 'Label | https://url')"
          >
            <Input.TextArea rows={2} />
          </Form.Item>
          <Form.Item name="api_names" label="API names (one per line)">
            <Input.TextArea rows={2} placeholder="POST /ledger/entries" />
          </Form.Item>
          <Form.Item name="kafka_event_names" label="Kafka event names (one per line)">
            <Input.TextArea rows={2} placeholder="ledger.entry.created" />
          </Form.Item>
          <Form.Item name="notes" label="Notes">
            <Input.TextArea rows={2} />
          </Form.Item>
        </Form>
      </Modal>

      {/* Upload diagram */}
      <Modal
        title="Upload C1–C4 diagram"
        open={!!uploadFor}
        onCancel={() => {
          setUploadFor(null);
          setPending(null);
        }}
        onOk={() => uploadMut.mutate()}
        okButtonProps={{ disabled: !pending }}
        confirmLoading={uploadMut.isPending}
        okText="Upload"
      >
        <Space direction="vertical" style={{ width: "100%" }}>
          <Select
            style={{ width: "100%" }}
            value={uploadLevel}
            onChange={setUploadLevel}
            options={config.diagram_levels.map((d) => ({ value: d.value, label: d.label }))}
          />
          <Upload
            beforeUpload={(file) => {
              setPending({ uid: file.uid, name: file.name, originFileObj: file } as UploadFile);
              return false; // prevent auto-upload; we POST manually
            }}
            onRemove={() => setPending(null)}
            fileList={pending ? [pending] : []}
            maxCount={1}
          >
            <Button icon={<UploadOutlined />}>Choose file</Button>
          </Upload>
          <span style={{ color: "#999", fontSize: 12 }}>
            Allowed: {config.uploads.allowed_extensions.join(", ")} · max{" "}
            {config.uploads.max_upload_mb} MB
          </span>
        </Space>
      </Modal>
    </div>
  );
}
