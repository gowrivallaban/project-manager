import { api } from "../client";

export interface DraftEmailResponse {
  subject: string;
  body: string;
}

export const draftEmail = (body: {
  context: string;
  to_name?: string;
  subject_hint?: string;
}) => api.post<DraftEmailResponse>("/ai/draft-email", body).then((r) => r.data);

export const execNarrative = (project_id: number) =>
  api
    .post<{ narrative: string }>("/ai/exec-narrative", { project_id })
    .then((r) => r.data);
