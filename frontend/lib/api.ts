import type {
  Incident,
  IncidentDetail,
  ServiceRead,
  Stats,
  TimelineEvent,
  TriageResult,
} from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://127.0.0.1:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    cache: "no-store",
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* ignore */
    }
    throw new ApiError(detail, res.status);
  }
  return res.json() as Promise<T>;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export const api = {
  stats: () => request<Stats>("/api/stats"),

  listServices: () => request<ServiceRead[]>("/api/services"),

  listIncidents: (params: Record<string, string | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "" && v !== false) qs.set(k, String(v));
    });
    const q = qs.toString();
    return request<Incident[]>(`/api/incidents${q ? `?${q}` : ""}`);
  },

  getIncident: (id: number | string) =>
    request<IncidentDetail>(`/api/incidents/${id}`),

  createIncident: (payload: Record<string, unknown>) =>
    request<IncidentDetail>("/api/incidents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateIncident: (id: number | string, payload: Record<string, unknown>) =>
    request<IncidentDetail>(`/api/incidents/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  addComment: (id: number | string, body: string, author = "operator") =>
    request<TimelineEvent>(`/api/incidents/${id}/comments`, {
      method: "POST",
      body: JSON.stringify({ author, body }),
    }),

  triageIncident: (id: number | string) =>
    request<IncidentDetail>(`/api/incidents/${id}/triage`, { method: "POST" }),

  generatePostmortem: (id: number | string) =>
    request<{ incident_id: number; postmortem: string }>(
      `/api/incidents/${id}/postmortem`,
      { method: "POST" },
    ),

  triagePreview: (title: string, description: string) =>
    request<TriageResult>("/api/ai/triage", {
      method: "POST",
      body: JSON.stringify({ title, description }),
    }),

  aiStatus: () => request<{ enabled: boolean; model: string }>("/api/ai/status"),

  chatUrl: () => `${API_BASE}/api/ai/chat`,
};
