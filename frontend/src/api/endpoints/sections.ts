import { api } from "../client";
import type {
  ActionItem,
  ImpactedApplication,
  Meeting,
  Milestone,
  OverdueActionItem,
  RagHistoryEntry,
  Risk,
  StatusUpdate,
} from "../../types/sections";

// Generic helpers for project-scoped collections.
const base = (pid: number, collection: string) => `/projects/${pid}/${collection}`;

// ── Impacted applications ────────────────────────────────────────────────────
export const impactedApps = {
  list: (pid: number) =>
    api.get<ImpactedApplication[]>(base(pid, "impacted-applications")).then((r) => r.data),
  create: (pid: number, body: Partial<ImpactedApplication>) =>
    api.post<ImpactedApplication>(base(pid, "impacted-applications"), body).then((r) => r.data),
  update: (pid: number, id: number, body: Partial<ImpactedApplication>) =>
    api
      .patch<ImpactedApplication>(`${base(pid, "impacted-applications")}/${id}`, body)
      .then((r) => r.data),
  remove: (pid: number, id: number) =>
    api.delete(`${base(pid, "impacted-applications")}/${id}`),
};

// ── Meetings + action items ──────────────────────────────────────────────────
export const meetings = {
  list: (pid: number) => api.get<Meeting[]>(base(pid, "meetings")).then((r) => r.data),
  create: (pid: number, body: Partial<Meeting>) =>
    api.post<Meeting>(base(pid, "meetings"), body).then((r) => r.data),
  update: (pid: number, id: number, body: Partial<Meeting>) =>
    api.patch<Meeting>(`${base(pid, "meetings")}/${id}`, body).then((r) => r.data),
  remove: (pid: number, id: number) => api.delete(`${base(pid, "meetings")}/${id}`),
  createItem: (pid: number, mid: number, body: Partial<ActionItem>) =>
    api
      .post<ActionItem>(`${base(pid, "meetings")}/${mid}/action-items`, body)
      .then((r) => r.data),
  updateItem: (pid: number, mid: number, id: number, body: Partial<ActionItem>) =>
    api
      .patch<ActionItem>(`${base(pid, "meetings")}/${mid}/action-items/${id}`, body)
      .then((r) => r.data),
  removeItem: (pid: number, mid: number, id: number) =>
    api.delete(`${base(pid, "meetings")}/${mid}/action-items/${id}`),
  overdueItems: (pid: number) =>
    api
      .get<OverdueActionItem[]>(base(pid, "action-items"), { params: { overdue: true } })
      .then((r) => r.data),
};

// ── Risks & blockers ─────────────────────────────────────────────────────────
export const risks = {
  list: (pid: number) => api.get<Risk[]>(base(pid, "risks")).then((r) => r.data),
  create: (pid: number, body: Record<string, unknown>) =>
    api.post<Risk>(base(pid, "risks"), body).then((r) => r.data),
  update: (pid: number, id: number, body: Record<string, unknown>) =>
    api.patch<Risk>(`${base(pid, "risks")}/${id}`, body).then((r) => r.data),
  remove: (pid: number, id: number) => api.delete(`${base(pid, "risks")}/${id}`),
};

// ── Milestones ───────────────────────────────────────────────────────────────
export const milestones = {
  list: (pid: number) => api.get<Milestone[]>(base(pid, "milestones")).then((r) => r.data),
  create: (pid: number, body: Partial<Milestone>) =>
    api.post<Milestone>(base(pid, "milestones"), body).then((r) => r.data),
  update: (pid: number, id: number, body: Partial<Milestone>) =>
    api.patch<Milestone>(`${base(pid, "milestones")}/${id}`, body).then((r) => r.data),
  remove: (pid: number, id: number) => api.delete(`${base(pid, "milestones")}/${id}`),
};

// ── Status log + RAG history ─────────────────────────────────────────────────
export const statusLog = {
  list: (pid: number) =>
    api.get<StatusUpdate[]>(base(pid, "status-updates")).then((r) => r.data),
  create: (pid: number, note: string) =>
    api.post<StatusUpdate>(base(pid, "status-updates"), { note }).then((r) => r.data),
  ragHistory: (pid: number) =>
    api.get<RagHistoryEntry[]>(base(pid, "rag-history")).then((r) => r.data),
};
