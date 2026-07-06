import { api, TOKEN_KEY } from "../client";

export interface SpecLink {
  label: string;
  url: string;
}

export interface Attachment {
  id: number;
  solution_intent_id: number;
  diagram_level: string;
  original_filename: string;
  content_type?: string | null;
  size_bytes?: number | null;
  uploaded_at: string;
}

export interface SolutionIntent {
  id: number;
  project_id: number;
  impacted_application_id: number;
  version: string;
  api_spec_links: SpecLink[];
  kafka_spec_links: SpecLink[];
  api_names: string[];
  kafka_event_names: string[];
  notes?: string | null;
  attachments: Attachment[];
}

const base = (pid: number) => `/projects/${pid}/solution-intents`;

export const solutionIntents = {
  list: (pid: number) => api.get<SolutionIntent[]>(base(pid)).then((r) => r.data),
  create: (pid: number, body: Partial<SolutionIntent>) =>
    api.post<SolutionIntent>(base(pid), body).then((r) => r.data),
  update: (pid: number, id: number, body: Partial<SolutionIntent>) =>
    api.patch<SolutionIntent>(`${base(pid)}/${id}`, body).then((r) => r.data),
  remove: (pid: number, id: number) => api.delete(`${base(pid)}/${id}`),
  uploadAttachment: (pid: number, id: number, file: File, level: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("diagram_level", level);
    return api
      .post<Attachment>(`${base(pid)}/${id}/attachments`, fd)
      .then((r) => r.data);
  },
  removeAttachment: (attachmentId: number) => api.delete(`/attachments/${attachmentId}`),
};

/**
 * Download flows through the backend (auth required), so we fetch as a blob
 * and open it in a new tab rather than linking directly.
 */
export async function openAttachment(attachmentId: number): Promise<void> {
  const token = localStorage.getItem(TOKEN_KEY);
  const resp = await fetch(`/api/attachments/${attachmentId}/download`, {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!resp.ok) throw new Error("Download failed");
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank", "noopener,noreferrer");
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
