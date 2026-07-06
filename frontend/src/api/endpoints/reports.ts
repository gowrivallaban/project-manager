import { api } from "../client";
import type { AuditEntry, ExecutiveSummary } from "../../types/reports";

export const executiveSummary = (pid: number) =>
  api.get<ExecutiveSummary>(`/projects/${pid}/executive-summary`).then((r) => r.data);

export const auditLog = (pid: number, params?: { entity_type?: string; limit?: number }) =>
  api
    .get<AuditEntry[]>(`/projects/${pid}/audit`, { params })
    .then((r) => r.data);

/**
 * Download a section export as a file. Goes through axios (Bearer header required),
 * then triggers a browser download via a programmatic anchor + object URL.
 */
export async function downloadExport(
  pid: number,
  section: string,
  format: "pdf" | "excel",
): Promise<void> {
  const res = await api.get(`/projects/${pid}/export/${section}`, {
    params: { format },
    responseType: "blob",
  });

  // Prefer the server-provided filename from Content-Disposition.
  const disposition = res.headers["content-disposition"] as string | undefined;
  const match = disposition?.match(/filename="?([^"]+)"?/);
  const ext = format === "excel" ? "xlsx" : "pdf";
  const filename = match?.[1] || `${section}.${ext}`;

  const url = window.URL.createObjectURL(res.data as Blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.URL.revokeObjectURL(url);
}
