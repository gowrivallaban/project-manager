export type Role = "admin" | "user";

export interface User {
  id: number;
  username: string;
  email: string;
  full_name?: string | null;
  employee_id?: string | null;
  role: Role;
  is_active: boolean;
  must_change_password: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface RagStatus {
  value: string;
  label: string;
  color: string;
}

export interface EpicStatus {
  value: string;
  label: string;
  percent: number;
}

export interface Section {
  key: string;
  label: string;
  order: number;
  enabled: boolean;
}

export interface SortOption {
  value: string;
  label: string;
}

export interface EmailTemplate {
  subject: string;
  body: string;
}

export interface FrontendConfig {
  app: { name: string; company_name: string; env: "local" | "dev" };
  rag_statuses: RagStatus[];
  meeting_frequencies: string[];
  diagram_levels: { value: string; label: string }[];
  epic_statuses: EpicStatus[];
  action_item_statuses: string[];
  risk_kinds: string[];
  risk_statuses: string[];
  risk_severities: string[];
  milestone_statuses: string[];
  sections: Section[];
  landing: {
    sort_options: SortOption[];
    default_sort: { value: string; order: "asc" | "desc" };
  };
  uploads: { max_upload_mb: number; allowed_extensions: string[] };
  jira: { enabled: boolean; browse_url_template: string };
  ai: { enabled: boolean; write_actions_enabled: boolean; suggestions: string[] };
  email: { address_pattern: string; templates: Record<string, EmailTemplate> };
  exports: { formats: ("pdf" | "excel")[] };
}
