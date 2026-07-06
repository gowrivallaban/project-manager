// Shapes returned by GET /projects/{id}/executive-summary and /audit.

export interface CompletionItem {
  title: string;
  percent: number;
  source: string;
}

export interface RagTrendPoint {
  changed_at: string;
  status: string;
}

export interface ExecutiveSummary {
  generated_snapshot: {
    name: string;
    rag_status: string;
    go_live_date?: string | null;
    completion_percent: number;
    completion_source: string;
  };
  completion: {
    percent: number;
    source: string;
    items: CompletionItem[];
  };
  rag_trend: RagTrendPoint[];
  risks_summary: {
    open: number;
    total: number;
    by_status: Record<string, number>;
    by_severity: Record<string, number>;
  };
  milestones: {
    title: string;
    start_date?: string | null;
    due_date: string;
    status: string;
  }[];
  meetings_count: number;
  impacted_apps: { product_name: string; seal_id: string }[];
  overdue_action_items: {
    description: string;
    meeting: string;
    due_date: string;
  }[];
}

export interface AuditEntry {
  id: number;
  project_id?: number | null;
  entity_type: string;
  entity_id?: number | null;
  entity_label?: string | null;
  action: string;
  changes: Record<string, unknown>;
  actor_username?: string | null;
  via_ai: boolean;
  created_at: string;
}
