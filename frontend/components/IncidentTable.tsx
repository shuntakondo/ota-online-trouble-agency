import Link from "next/link";
import { SeverityBadge, SlaBadge, StatusBadge } from "./Badges";
import { formatMinutes, relativeTime } from "@/lib/format";
import type { Incident } from "@/lib/types";

export function IncidentTable({ incidents }: { incidents: Incident[] }) {
  if (incidents.length === 0) {
    return (
      <div className="panel p-10 text-center text-sm text-zinc-500">
        No incidents match the current filter.
      </div>
    );
  }
  return (
    <div className="panel overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-line text-left text-[11px] uppercase tracking-wide text-zinc-500">
              <th className="px-4 py-2.5 font-medium">Incident</th>
              <th className="px-3 py-2.5 font-medium">Severity</th>
              <th className="px-3 py-2.5 font-medium">Status</th>
              <th className="px-3 py-2.5 font-medium">Service</th>
              <th className="px-3 py-2.5 font-medium">Assignee</th>
              <th className="px-3 py-2.5 font-medium">SLA</th>
              <th className="px-3 py-2.5 font-medium">Age</th>
            </tr>
          </thead>
          <tbody>
            {incidents.map((inc) => (
              <tr
                key={inc.id}
                className="border-b border-line/60 last:border-0 transition-colors hover:bg-ink-600/50"
              >
                <td className="max-w-sm px-4 py-3">
                  <Link href={`/incidents/${inc.id}`} className="group block">
                    <span className="font-mono text-[11px] text-zinc-500">{inc.reference}</span>
                    <div className="truncate font-medium text-zinc-100 group-hover:text-brand-glow">
                      {inc.title}
                    </div>
                  </Link>
                </td>
                <td className="px-3 py-3"><SeverityBadge severity={inc.severity} /></td>
                <td className="px-3 py-3"><StatusBadge status={inc.status} /></td>
                <td className="px-3 py-3 text-zinc-400">{inc.service?.name ?? "—"}</td>
                <td className="px-3 py-3 text-zinc-400">{inc.assignee ?? "Unassigned"}</td>
                <td className="px-3 py-3">
                  {inc.is_open ? (
                    <SlaBadge sla={inc.sla} />
                  ) : (
                    <span className="text-xs text-zinc-500">
                      resolved in {formatMinutes(inc.time_to_resolve_minutes)}
                    </span>
                  )}
                </td>
                <td className="px-3 py-3 text-xs text-zinc-500">{relativeTime(inc.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
