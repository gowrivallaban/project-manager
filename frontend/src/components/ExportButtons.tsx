import { useState } from "react";
import { App as AntApp, Button, Space } from "antd";
import { FileExcelOutlined, FilePdfOutlined } from "@ant-design/icons";
import { downloadExport } from "../api/endpoints/reports";
import { useConfig } from "../config/ConfigContext";

/**
 * PDF / Excel download buttons for a given project section. Only the formats
 * enabled in YAML (`exports.formats`) are shown.
 */
export default function ExportButtons({
  projectId,
  section,
}: {
  projectId: number;
  section: string;
}) {
  const config = useConfig();
  const { message } = AntApp.useApp();
  const [busy, setBusy] = useState<"pdf" | "excel" | null>(null);

  const run = async (format: "pdf" | "excel") => {
    setBusy(format);
    try {
      await downloadExport(projectId, section, format);
    } catch {
      message.error(`Could not generate ${format.toUpperCase()} export`);
    } finally {
      setBusy(null);
    }
  };

  const formats = config.exports?.formats ?? [];

  return (
    <Space>
      {formats.includes("pdf") && (
        <Button
          icon={<FilePdfOutlined />}
          loading={busy === "pdf"}
          disabled={busy !== null}
          onClick={() => run("pdf")}
        >
          PDF
        </Button>
      )}
      {formats.includes("excel") && (
        <Button
          icon={<FileExcelOutlined />}
          loading={busy === "excel"}
          disabled={busy !== null}
          onClick={() => run("excel")}
        >
          Excel
        </Button>
      )}
    </Space>
  );
}
