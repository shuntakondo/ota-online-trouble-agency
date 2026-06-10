import {
  SERVICE_STATUS_META,
  SEVERITY_META,
  SLA_META,
  STATUS_META,
} from "@/lib/format";
import type { IncidentStatus, ServiceStatus, Severity, SlaInfo } from "@/lib/types";

export function SeverityBadge({ severity }: { severity: Severity }) {
  const m = SEVERITY_META[severity];
  return (
    <span className={`pill ${m.bg} ${m.border} ${m.text}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${m.dot}`} />
      {m.label}
    </span>
  );
}

export function StatusBadge({ status }: { status: IncidentStatus }) {
  const m = STATUS_META[status];
  return <span className={`pill border-transparent ${m.bg} ${m.text}`}>{m.label}</span>;
}

export function SlaBadge({ sla }: { sla: SlaInfo }) {
  const m = SLA_META[sla.state] ?? SLA_META.on_track;
  return <span className={`pill border-transparent ${m.bg} ${m.text}`}>{m.label}</span>;
}

export function ServiceStatusDot({ status }: { status: ServiceStatus }) {
  const m = SERVICE_STATUS_META[status];
  return (
    <span className={`inline-flex items-center gap-2 text-xs ${m.text}`}>
      <span className={`h-2 w-2 rounded-full ${m.dot}`} />
      {m.label}
    </span>
  );
}
