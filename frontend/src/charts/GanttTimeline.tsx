import { Empty, Tooltip, Typography } from "antd";
import dayjs from "dayjs";
import type { Milestone } from "../types/sections";

const STATUS_COLOR: Record<string, string> = {
  planned: "#8c8c8c",
  in_progress: "#1668dc",
  done: "#30a46c",
  slipped: "#e5484d",
};

/**
 * Lightweight CSS-grid Gantt: one row per milestone, bars positioned by date.
 * A dedicated Gantt library would be overkill for this.
 */
export default function GanttTimeline({ milestones }: { milestones: Milestone[] }) {
  if (!milestones.length) return <Empty description="No milestones yet" />;

  const dates = milestones.flatMap((m) => [m.start_date || m.due_date, m.due_date]);
  const min = dayjs(dates.reduce((a, b) => (dayjs(a).isBefore(b) ? a : b)));
  const max = dayjs(dates.reduce((a, b) => (dayjs(a).isAfter(b) ? a : b)));
  const span = Math.max(max.diff(min, "day"), 1);

  const pct = (d: string) => (dayjs(d).diff(min, "day") / span) * 100;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {milestones.map((m) => {
        const start = m.start_date || m.due_date;
        const left = pct(start);
        const width = Math.max(pct(m.due_date) - left, 1.5);
        return (
          <div key={m.id} style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 12 }}>
            <Typography.Text ellipsis style={{ lineHeight: "24px" }}>
              {m.title}
            </Typography.Text>
            <div style={{ position: "relative", height: 24, background: "#f0f0f0", borderRadius: 4 }}>
              <Tooltip title={`${start} → ${m.due_date} (${m.status})`}>
                <div
                  style={{
                    position: "absolute",
                    left: `${left}%`,
                    width: `${width}%`,
                    minWidth: 6,
                    height: "100%",
                    background: STATUS_COLOR[m.status] || "#8c8c8c",
                    borderRadius: 4,
                  }}
                />
              </Tooltip>
            </div>
          </div>
        );
      })}
      <div style={{ display: "grid", gridTemplateColumns: "180px 1fr", gap: 12, marginTop: 4 }}>
        <span />
        <div style={{ display: "flex", justifyContent: "space-between" }}>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            {min.format("MMM D, YYYY")}
          </Typography.Text>
          <Typography.Text type="secondary" style={{ fontSize: 12 }}>
            {max.format("MMM D, YYYY")}
          </Typography.Text>
        </div>
      </div>
    </div>
  );
}
