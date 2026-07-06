export interface JiraInitiative {
  key: string;
  url: string;
}

export interface ProjectSummary {
  id: number;
  name: string;
  rag_status: string;
  start_date?: string | null;
  go_live_date?: string | null;
  created_at: string;
}

export interface Deliverable {
  id: number;
  project_id: number;
  kind: "deliverable" | "epic";
  title: string;
  description?: string | null;
  jira_key?: string | null;
  status: string;
  percent_complete?: number | null;
  sort_order: number;
}

export interface Project {
  id: number;
  name: string;
  description?: string | null;
  jira_initiatives: JiraInitiative[];
  pm_name?: string | null;
  pm_employee_id?: string | null;
  tpm_name?: string | null;
  tpm_employee_id?: string | null;
  tech_lead_name?: string | null;
  tech_lead_employee_id?: string | null;
  testing_lead_name?: string | null;
  testing_lead_employee_id?: string | null;
  start_date?: string | null;
  go_live_date?: string | null;
  rag_status: string;
  created_at: string;
  updated_at: string;
  deliverables: Deliverable[];
}

export interface ProjectInput {
  name: string;
  description?: string;
  jira_initiatives?: JiraInitiative[];
  pm_name?: string;
  pm_employee_id?: string;
  tpm_name?: string;
  tpm_employee_id?: string;
  tech_lead_name?: string;
  tech_lead_employee_id?: string;
  testing_lead_name?: string;
  testing_lead_employee_id?: string;
  start_date?: string | null;
  go_live_date?: string | null;
  rag_status: string;
}

export type SortField = "created_at" | "go_live_date" | "rag_status";
export type SortOrder = "asc" | "desc";
