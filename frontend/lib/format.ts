import type { IncidentStatus, ServiceStatus, Severity } from "./types";

export function relativeTime(iso: string): string {
  const then = new Date(iso).getTime();
  const diff = Date.now() - then;
  const min = Math.round(diff / 60000);
  if (min < 1) return "just now";
  if (min < 60) return `${min}m ago`;
  const hours = Math.round(min / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.round(hours / 24);
  return `${days}d ago`;
}

export function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatMinutes(min: number | null | undefined): string {
  if (min === null || min === undefined) return "—";
  if (min < 60) return `${Math.round(min)}m`;
  const hours = min / 60;
  if (hours < 24) return `${hours.toFixed(1)}h`;
  return `${(hours / 24).toFixed(1)}d`;
}

export const SEVERITY_META: Record<
  Severity,
  { label: string; text: string; bg: string; border: string; dot: string }
> = {
  SEV1: { label: "SEV1", text: "text-rose-300", bg: "bg-rose-500/10", border: "border-rose-500/40", dot: "bg-rose-400" },
  SEV2: { label: "SEV2", text: "text-orange-300", bg: "bg-orange-500/10", border: "border-orange-500/40", dot: "bg-orange-400" },
  SEV3: { label: "SEV3", text: "text-amber-200", bg: "bg-amber-400/10", border: "border-amber-400/40", dot: "bg-amber-300" },
  SEV4: { label: "SEV4", text: "text-sky-300", bg: "bg-sky-500/10", border: "border-sky-500/40", dot: "bg-sky-400" },
};

export const STATUS_META: Record<IncidentStatus, { label: string; text: string; bg: string }> = {
  triage: { label: "Triage", text: "text-zinc-300", bg: "bg-zinc-500/15" },
  investigating: { label: "Investigating", text: "text-amber-200", bg: "bg-amber-500/15" },
  identified: { label: "Identified", text: "text-violet-200", bg: "bg-violet-500/15" },
  monitoring: { label: "Monitoring", text: "text-sky-200", bg: "bg-sky-500/15" },
  resolved: { label: "Resolved", text: "text-emerald-200", bg: "bg-emerald-500/15" },
  closed: { label: "Closed", text: "text-zinc-400", bg: "bg-zinc-600/20" },
};

export const SERVICE_STATUS_META: Record<
  ServiceStatus,
  { label: string; text: string; dot: string }
> = {
  operational: { label: "Operational", text: "text-emerald-300", dot: "bg-emerald-400" },
  degraded: { label: "Degraded", text: "text-amber-300", dot: "bg-amber-400" },
  partial_outage: { label: "Partial outage", text: "text-orange-300", dot: "bg-orange-400" },
  major_outage: { label: "Major outage", text: "text-rose-300", dot: "bg-rose-400" },
};

export const SLA_META: Record<string, { label: string; text: string; bg: string }> = {
  on_track: { label: "On track", text: "text-emerald-300", bg: "bg-emerald-500/10" },
  at_risk: { label: "At risk", text: "text-amber-300", bg: "bg-amber-500/10" },
  breached: { label: "SLA breached", text: "text-rose-300", bg: "bg-rose-500/10" },
  met: { label: "SLA met", text: "text-emerald-300", bg: "bg-emerald-500/10" },
};

export const STATUS_FLOW: IncidentStatus[] = [
  "triage",
  "investigating",
  "identified",
  "monitoring",
  "resolved",
  "closed",
];
