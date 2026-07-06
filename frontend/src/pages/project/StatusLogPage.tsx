import { useState } from "react";
import { App as AntApp, Button, Card, Col, Empty, Form, Input, Modal, Row, Timeline } from "antd";
import dayjs from "dayjs";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { statusLog } from "../../api/endpoints/sections";
import { useConfig } from "../../config/ConfigContext";
import { useIsAdmin } from "../../auth/AuthContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import RagBadge from "../../components/RagBadge";
import SectionHeader from "../../components/SectionHeader";

export default function StatusLogPage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const isAdmin = useIsAdmin();
  const qc = useQueryClient();
  const { message } = AntApp.useApp();
  const [open, setOpen] = useState(false);
  const [form] = Form.useForm();

  const { data: notes } = useQuery({
    queryKey: ["status-updates", project.id],
    queryFn: () => statusLog.list(project.id),
  });
  const { data: ragHistory } = useQuery({
    queryKey: ["rag-history", project.id],
    queryFn: () => statusLog.ragHistory(project.id),
  });

  const addMut = useMutation({
    mutationFn: (note: string) => statusLog.create(project.id, note),
    onSuccess: () => {
      message.success("Status note added");
      setOpen(false);
      form.resetFields();
      qc.invalidateQueries({ queryKey: ["status-updates", project.id] });
    },
  });

  const ragColor = (v?: string | null) =>
    config.rag_statuses.find((r) => r.value === v)?.color || "#8c8c8c";

  return (
    <div>
      <SectionHeader
        title="Status Log"
        extra={
          isAdmin && (
            <Button type="primary" onClick={() => setOpen(true)}>
              Add status note
            </Button>
          )
        }
      />
      <Row gutter={16}>
        <Col xs={24} lg={14}>
          <Card title="PM status notes">
            {!notes?.length ? (
              <Empty description="No status notes yet" />
            ) : (
              <Timeline
                items={notes.map((n) => ({
                  color: ragColor(n.rag_status),
                  children: (
                    <div>
                      <div style={{ marginBottom: 4 }}>
                        {n.rag_status && <RagBadge value={n.rag_status} />}
                        <span style={{ color: "#999", marginLeft: 8 }}>
                          {dayjs(n.created_at).format("MMM D, YYYY HH:mm")} · {n.author_name}
                        </span>
                      </div>
                      <div style={{ whiteSpace: "pre-wrap" }}>{n.note}</div>
                    </div>
                  ),
                }))}
              />
            )}
          </Card>
        </Col>
        <Col xs={24} lg={10}>
          <Card title="RAG history">
            {!ragHistory?.length ? (
              <Empty description="No RAG changes yet" />
            ) : (
              <Timeline
                items={ragHistory.map((h) => ({
                  color: ragColor(h.new_status),
                  children: (
                    <div>
                      <span>
                        {h.old_status ? (
                          <>
                            <RagBadge value={h.old_status} /> →{" "}
                          </>
                        ) : (
                          <span style={{ color: "#999" }}>Created at </span>
                        )}
                        <RagBadge value={h.new_status} />
                      </span>
                      <div style={{ color: "#999", fontSize: 12, marginTop: 4 }}>
                        {dayjs(h.changed_at).format("MMM D, YYYY HH:mm")} ·{" "}
                        {h.changed_by_username || "system"}
                      </div>
                    </div>
                  ),
                }))}
              />
            )}
          </Card>
        </Col>
      </Row>

      <Modal
        title="Add status note"
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        confirmLoading={addMut.isPending}
        okText="Add"
      >
        <p style={{ color: "#999" }}>
          The current RAG status (<RagBadge value={project.rag_status} />) is captured with the
          note.
        </p>
        <Form form={form} layout="vertical" onFinish={(v) => addMut.mutate(v.note)}>
          <Form.Item name="note" label="Note" rules={[{ required: true }]}>
            <Input.TextArea rows={4} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
