import { api } from "../client";
import type {
  Deliverable,
  Project,
  ProjectInput,
  ProjectSummary,
  SortField,
  SortOrder,
} from "../../types/project";

export interface ListParams {
  search?: string;
  rag_status?: string;
  sort?: SortField;
  order?: SortOrder;
}

export async function listProjects(params: ListParams): Promise<ProjectSummary[]> {
  const { data } = await api.get<ProjectSummary[]>("/projects", { params });
  return data;
}

export async function getProject(id: number): Promise<Project> {
  const { data } = await api.get<Project>(`/projects/${id}`);
  return data;
}

export async function createProject(input: ProjectInput): Promise<Project> {
  const { data } = await api.post<Project>("/projects", input);
  return data;
}

export async function updateProject(
  id: number,
  input: Partial<ProjectInput>,
): Promise<Project> {
  const { data } = await api.patch<Project>(`/projects/${id}`, input);
  return data;
}

export async function deleteProject(id: number): Promise<void> {
  await api.delete(`/projects/${id}`);
}

// ── Deliverables ─────────────────────────────────────────────────────────────
export type DeliverableInput = Omit<Deliverable, "id" | "project_id">;

export async function listDeliverables(projectId: number): Promise<Deliverable[]> {
  const { data } = await api.get<Deliverable[]>(`/projects/${projectId}/deliverables`);
  return data;
}

export async function createDeliverable(
  projectId: number,
  input: Partial<DeliverableInput>,
): Promise<Deliverable> {
  const { data } = await api.post<Deliverable>(`/projects/${projectId}/deliverables`, input);
  return data;
}

export async function updateDeliverable(
  projectId: number,
  id: number,
  input: Partial<DeliverableInput>,
): Promise<Deliverable> {
  const { data } = await api.patch<Deliverable>(
    `/projects/${projectId}/deliverables/${id}`,
    input,
  );
  return data;
}

export async function deleteDeliverable(projectId: number, id: number): Promise<void> {
  await api.delete(`/projects/${projectId}/deliverables/${id}`);
}
