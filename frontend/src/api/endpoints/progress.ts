import { api } from "../client";

export interface ProgressItem {
  deliverable_id: number;
  title: string;
  jira_key?: string | null;
  percent: number;
  done_count?: number | null;
  total_count?: number | null;
  source: "manual" | "jira";
}

export interface ProjectProgress {
  percent: number;
  source: "manual" | "jira" | "mixed";
  fetched_at: string;
  items: ProgressItem[];
}

export async function getProjectProgress(projectId: number): Promise<ProjectProgress> {
  const { data } = await api.get<ProjectProgress>(`/projects/${projectId}/progress`);
  return data;
}
