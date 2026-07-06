import { Progress, Typography } from "antd";
import { useQuery } from "@tanstack/react-query";
import { getProjectProgress } from "../api/endpoints/progress";

/**
 * Live per-project completion bar (requirement 9). Fires its own query so the
 * landing list renders instantly and each card fills in independently.
 */
export default function ProjectProgress({ projectId }: { projectId: number }) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["progress", projectId],
    queryFn: () => getProjectProgress(projectId),
    staleTime: 60_000,
    retry: false,
  });

  if (isLoading) return <Progress percent={0} status="active" showInfo={false} />;
  if (isError || !data) {
    return <Typography.Text type="secondary">Progress unavailable</Typography.Text>;
  }
  return (
    <div>
      <Progress percent={data.percent} size="small" />
      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
        {data.source === "jira"
          ? "Live from Jira"
          : data.source === "mixed"
            ? "Jira + manual"
            : "Manual tracking"}
      </Typography.Text>
    </div>
  );
}
