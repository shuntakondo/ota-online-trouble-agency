export type Severity = "SEV1" | "SEV2" | "SEV3" | "SEV4";

export type IncidentStatus =
  | "triage"
  | "investigating"
  | "identified"
  | "monitoring"
  | "resolved"
  | "closed";

export type ServiceStatus =
  | "operational"
  | "degraded"
  | "partial_outage"
  | "major_outage";

export type IncidentSource = "monitoring" | "customer" | "internal" | "ai";

export type TimelineKind =
  | "created"
  | "comment"
  | "status_change"
  | "severity_change"
  | "assignment"
  | "ai_triage"
  | "ai_note"
  | "resolved"
  | "postmortem";

export interface SlaInfo {
  target_minutes: number;
  elapsed_minutes: number;
  remaining_minutes: number;
  breached: boolean;
  state: "on_track" | "at_risk" | "breached" | "met";
}

export interface ServiceSummary {
  id: number;
  name: string;
  status: ServiceStatus;
}

export interface TimelineEvent {
  id: number;
  incident_id: number;
  kind: TimelineKind;
  author: string;
  body: string;
  meta?: Record<string, unknown> | null;
  created_at: string;
}

export interface SimilarIncident {
  id: number;
  reference: string;
  title: string;
  severity: Severity;
  status: IncidentStatus;
  score: number;
  resolved_at?: string | null;
}

export interface TriageResult {
  severity: Severity;
  category: string;
  summary: string;
  suggested_actions: string[];
  likely_root_causes: string[];
  confidence: number;
}

export interface Incident {
  id: number;
  reference: string;
  title: string;
  description: string;
  impact: string;
  severity: Severity;
  status: IncidentStatus;
  source: IncidentSource;
  service?: ServiceSummary | null;
  assignee?: string | null;
  reporter?: string | null;
  tags: string[];
  ai_triage?: TriageResult | null;
  postmortem?: string | null;
  created_at: string;
  updated_at: string;
  acknowledged_at?: string | null;
  resolved_at?: string | null;
  is_open: boolean;
  time_to_acknowledge_minutes?: number | null;
  time_to_resolve_minutes?: number | null;
  sla: SlaInfo;
}

export interface IncidentDetail extends Incident {
  events: TimelineEvent[];
  similar: SimilarIncident[];
}

export interface ServiceRead {
  id: number;
  name: string;
  description: string;
  status: ServiceStatus;
  owner?: string | null;
  created_at: string;
  open_incident_count: number;
}

export interface TrendPoint {
  date: string;
  opened: number;
  resolved: number;
}

export interface Stats {
  total: number;
  open: number;
  resolved_last_7d: number;
  by_severity: Record<Severity, number>;
  by_status: Record<IncidentStatus, number>;
  mtta_minutes: number | null;
  mttr_minutes: number | null;
  sla_compliance: number | null;
  open_breaching: number;
  trend: TrendPoint[];
  services: ServiceRead[];
  ai_enabled: boolean;
}
