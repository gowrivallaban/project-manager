import { Progress, Space, Table, Tag, Typography } from "antd";
import { useQuery } from "@tanstack/react-query";
import { getProjectProgress } from "../api/endpoints/progress";

/** Overall bar + per-deliverable breakdown for the Overview page. */
export default function CompletionBar({ projectId }: { projectId: number }) {
  const { data, isLoading } = useQuery({
    queryKey: ["progress", projectId],
    queryFn: () => getProjectProgress(projectId),
    staleTime: 60_000,
  });

  if (isLoading || !data) return <Progress percent={0} status="active" />;

  return (
    <Space direction="vertical" style={{ width: "100%" }}>
      <div>
        <Typography.Text strong>Overall completion</Typography.Text>
        <Progress percent={data.percent} />
        <Typography.Text type="secondary" style={{ fontSize: 12 }}>
          Source: {data.source}
        </Typography.Text>
      </div>
      {data.items.length > 0 && (
        <Table
          rowKey="deliverable_id"
          size="small"
          pagination={false}
          dataSource={data.items}
          columns={[
            { title: "Item", dataIndex: "title" },
            { title: "Type", dataIndex: "kind", render: (k: string) => <Tag>{k}</Tag> },
            {
              title: "Complete",
              dataIndex: "percent",
              render: (p: number) => <Progress percent={p} size="small" style={{ width: 160 }} />,
            },
            {
              title: "Source",
              dataIndex: "source",
              render: (s: string) => <Tag color={s === "jira" ? "geekblue" : "default"}>{s}</Tag>,
            },
          ]}
        />
      )}
    </Space>
  );
}
