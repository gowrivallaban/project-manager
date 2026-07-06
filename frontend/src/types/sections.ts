export interface ImpactedApplication {
  id: number;
  project_id: number;
  product_name: string;
  seal_id: string;
  product_owner_name?: string | null;
  product_owner_employee_id?: string | null;
  tech_lead_name?: string | null;
  tech_lead_employee_id?: string | null;
  architect_lead_name?: string | null;
  architect_lead_employee_id?: string | null;
  notes?: string | null;
}

export interface ActionItem {
  id: number;
  meeting_id: number;
  description: string;
  owner_name?: string | null;
  owner_employee_id?: string | null;
  due_date?: string | null;
  status: string;
}

export interface OverdueActionItem extends ActionItem {
  meeting_title: string;
}

export interface Meeting {
  id: number;
  project_id: number;
  title: string;
  notes?: string | null;
  frequency: string;
  start_time: string;
  end_time: string;
  meeting_link?: string | null;
  duration_minutes: number;
  action_items: ActionItem[];
}

export interface RiskAppRef {
  id: number;
  product_name: string;
  seal_id: string;
}

export interface Risk {
  id: number;
  project_id: number;
  kind: string;
  title: string;
  details?: string | null;
  due_date?: string | null;
  assigned_to_name?: string | null;
  assigned_to_employee_id?: string | null;
  status: string;
  severity?: string | null;
  impacted_applications: RiskAppRef[];
}

export interface Milestone {
  id: number;
  project_id: number;
  title: string;
  description?: string | null;
  start_date?: string | null;
  due_date: string;
  status: string;
  sort_order: number;
}

export interface StatusUpdate {
  id: number;
  project_id: number;
  author_id?: number | null;
  author_name?: string | null;
  note: string;
  rag_status?: string | null;
  created_at: string;
}

export interface RagHistoryEntry {
  id: number;
  project_id: number;
  old_status?: string | null;
  new_status: string;
  changed_by_username?: string | null;
  changed_at: string;
}
