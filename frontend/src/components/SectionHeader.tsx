import type { ReactNode } from "react";
import { Row, Space, Typography } from "antd";

/** Consistent section title bar with an optional action area on the right. */
export default function SectionHeader({
  title,
  extra,
}: {
  title: string;
  extra?: ReactNode;
}) {
  return (
    <Row justify="space-between" align="middle" style={{ marginBottom: 16 }}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        {title}
      </Typography.Title>
      <Space>{extra}</Space>
    </Row>
  );
}
