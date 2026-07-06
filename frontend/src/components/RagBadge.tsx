import { Tag } from "antd";
import { useConfig } from "../config/ConfigContext";

/** Renders a RAG status using the YAML-configured label + color. */
export default function RagBadge({ value }: { value: string }) {
  const config = useConfig();
  const rag = config.rag_statuses.find((r) => r.value === value);
  if (!rag) return <Tag>{value}</Tag>;
  return (
    <Tag color={rag.color} style={{ color: "#fff", fontWeight: 500 }}>
      {rag.label}
    </Tag>
  );
}
