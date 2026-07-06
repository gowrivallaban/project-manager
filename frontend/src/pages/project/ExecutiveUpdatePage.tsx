import { useState } from "react";
import {
  App as AntApp,
  Button,
  Card,
  Col,
  Empty,
  Input,
  Modal,
  Row,
  Space,
  Statistic,
  Table,
  Tag,
} from "antd";
import { RobotOutlined } from "@ant-design/icons";
import { useMutation, useQuery } from "@tanstack/react-query";
import dayjs from "dayjs";
import { execNarrative } from "../../api/endpoints/ai";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { executiveSummary } from "../../api/endpoints/reports";
import { useConfig } from "../../config/ConfigContext";
import { useProjectContext } from "../../layouts/useProjectContext";
import RagBadge from "../../components/RagBadge";
import SectionHeader from "../../components/SectionHeader";
import ExportButtons from "../../components/ExportButtons";

export default function ExecutiveUpdatePage() {
  const { project } = useProjectContext();
  const config = useConfig();
  const { message } = AntApp.useApp();
  const [draftOpen, setDraftOpen] = useState(false);
  const [draft, setDraft] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["executive-summary", project.id],
    queryFn: () => executiveSummary(project.id),
  });

  const narrativeMut = useMutation({
    mutationFn: () => execNarrative(project.id),
    onSuccess: (r) => {
      setDraft(r.narrative);
      setDraftOpen(true);
    },
    onError: () => message.error("Could not generate a draft"),
  });

  const ragColor = (v?: string | null) =>
    config.rag_statuses.find((r) => r.value === v)?.color || "#8c8c8c";
  const ragLabel = (v: string) =>
    config.rag_statuses.find((r) => r.value === v)?.label || v;

  const trendData =
    data?.rag_trend.map((p, i) => ({
      idx: i + 1,
      when: dayjs(p.changed_at).format("MMM D"),
      status: p.status,
      // Map RAG to a numeric band so the line renders (green high, red low).
      value: p.status === "green" ? 3 : p.status === "amber" ? 2 : 1,
    })) ?? [];

  const riskData = Object.entries(data?.risks_summary.by_status ?? {}).map(
    ([name, value]) => ({ name, value }),
  );
  const RISK_COLORS = ["#e5484d", "#f5a623", "#30a46c", "#1668dc", "#8c8c8c"];

  return (
    <div>
      <SectionHeader
        title="Executive Update"
        extra={
          <Space>
            {config.ai?.enabled && (
              <Button
                icon={<RobotOutlined />}
                loading={narrativeMut.isPending}
                onClick={() => narrativeMut.mutate()}
              >
                Generate draft
              </Button>
            )}
            <ExportButtons projectId={project.id} section="executive" />
          </Space>
        }
      />

      {isLoading || !data ? (
        <Card loading />
      ) : (
        <>
          <Row gutter={[16, 16]}>
            <Col xs={12} md={6}>
              <Card>
                <Statistic
                  title={`Completion (${data.completion.source})`}
                  value={data.completion.percent}
                  suffix="%"
                />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Open risks" value={data.risks_summary.open} />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <Statistic title="Overdue items" value={data.overdue_action_items.length} />
              </Card>
            </Col>
            <Col xs={12} md={6}>
              <Card>
                <div style={{ color: "rgba(0,0,0,.45)", fontSize: 14 }}>RAG status</div>
                <div style={{ marginTop: 8 }}>
                  <RagBadge value={project.rag_status} />
                </div>
                <div style={{ color: "#999", marginTop: 8, fontSize: 12 }}>
                  Go-live: {data.generated_snapshot.go_live_date || "—"}
                </div>
              </Card>
            </Col>
          </Row>

          <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
            <Col xs={24} lg={12}>
              <Card title="Work completion by deliverable">
                {data.completion.items.length ? (
                  <ResponsiveContainer width="100%" height={260}>
                    <BarChart
                      data={data.completion.items}
                      layout="vertical"
                      margin={{ left: 24, right: 16 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                      <XAxis type="number" domain={[0, 100]} unit="%" />
                      <YAxis type="category" dataKey="title" width={120} />
                      <Tooltip formatter={(v) => `${v}%`} />
                      <Bar dataKey="percent" fill="#1668dc" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <Empty description="No deliverables" />
                )}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card title="RAG trend">
                {trendData.length ? (
                  <ResponsiveContainer width="100%" height={260}>
                    <LineChart data={trendData} margin={{ left: 8, right: 16 }}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="when" />
                      <YAxis
                        domain={[0, 4]}
                        ticks={[1, 2, 3]}
                        tickFormatter={(v) =>
                          v === 3 ? "Green" : v === 2 ? "Amber" : v === 1 ? "Red" : ""
                        }
                      />
                      <Tooltip
                        formatter={(_v, _n, p) => ragLabel(p.payload.status)}
                        labelFormatter={(l) => `Change: ${l}`}
                      />
                      <Line
                        type="stepAfter"
                        dataKey="value"
                        stroke="#1668dc"
                        strokeWidth={2}
                        dot={{ r: 4 }}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <Empty description="No RAG history" />
                )}
              </Card>
            </Col>
          </Row>

          <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
            <Col xs={24} lg={12}>
              <Card title="Risk breakdown by status">
                {riskData.length ? (
                  <ResponsiveContainer width="100%" height={240}>
                    <PieChart>
                      <Pie
                        data={riskData}
                        dataKey="value"
                        nameKey="name"
                        outerRadius={80}
                        label
                      >
                        {riskData.map((_, i) => (
                          <Cell key={i} fill={RISK_COLORS[i % RISK_COLORS.length]} />
                        ))}
                      </Pie>
                      <Tooltip />
                      <Legend />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <Empty description="No risks" />
                )}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card title="Milestones">
                <Table
                  size="small"
                  rowKey={(_, i) => String(i)}
                  pagination={false}
                  dataSource={data.milestones}
                  locale={{ emptyText: <Empty description="No milestones" /> }}
                  columns={[
                    { title: "Milestone", dataIndex: "title" },
                    {
                      title: "Due",
                      dataIndex: "due_date",
                      render: (d: string) => dayjs(d).format("MMM D, YYYY"),
                    },
                    {
                      title: "Status",
                      dataIndex: "status",
                      render: (s: string) => <Tag>{s}</Tag>,
                    },
                  ]}
                />
              </Card>
            </Col>
          </Row>

          {data.overdue_action_items.length > 0 && (
            <Card title="Overdue action items" style={{ marginTop: 16 }}>
              <Table
                size="small"
                rowKey={(_, i) => String(i)}
                pagination={false}
                dataSource={data.overdue_action_items}
                columns={[
                  { title: "Item", dataIndex: "description" },
                  { title: "Meeting", dataIndex: "meeting" },
                  {
                    title: "Due",
                    dataIndex: "due_date",
                    render: (d: string) => (
                      <span style={{ color: ragColor("red") }}>
                        {dayjs(d).format("MMM D, YYYY")}
                      </span>
                    ),
                  },
                ]}
              />
            </Card>
          )}

          <Card title="Impacted applications" style={{ marginTop: 16 }}>
            <Table
              size="small"
              rowKey={(_, i) => String(i)}
              pagination={false}
              dataSource={data.impacted_apps}
              locale={{ emptyText: <Empty description="No impacted applications" /> }}
              columns={[
                { title: "Product", dataIndex: "product_name" },
                { title: "SEAL ID", dataIndex: "seal_id" },
              ]}
            />
          </Card>
        </>
      )}

      <Modal
        title="AI-generated executive draft"
        open={draftOpen}
        onCancel={() => setDraftOpen(false)}
        footer={[
          <Button
            key="copy"
            onClick={() => {
              navigator.clipboard?.writeText(draft);
              message.success("Copied to clipboard");
            }}
          >
            Copy
          </Button>,
          <Button key="close" type="primary" onClick={() => setDraftOpen(false)}>
            Done
          </Button>,
        ]}
      >
        <p style={{ color: "#999" }}>
          Review and edit before sharing — this is a draft grounded in the current metrics.
        </p>
        <Input.TextArea
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          autoSize={{ minRows: 6, maxRows: 16 }}
        />
      </Modal>
    </div>
  );
}
