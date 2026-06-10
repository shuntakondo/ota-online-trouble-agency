"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { formatMinutes } from "@/lib/format";
import type { Incident, Stats } from "@/lib/types";
import { DeclareButton, PageHeader } from "@/components/PageHeader";
import { StatCard } from "@/components/StatCard";
import { TrendChart } from "@/components/TrendChart";
import { IncidentTable } from "@/components/IncidentTable";
import { ServiceStatusDot } from "@/components/Badges";
import { SEVERITY_META } from "@/lib/format";

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.stats(), api.listIncidents({ open_only: true })])
      .then(([s, i]) => {
        setStats(s);
        setIncidents(i);
      })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <PageHeader
        title="Operations Dashboard"
        subtitle="Live view of incident load, SLA health, and service status."
      >
        <span className="hidden items-center gap-2 rounded-full border border-line bg-ink-700 px-3 py-1.5 text-xs text-zinc-400 sm:flex">
          <span className="h-2 w-2 animate-pulseDot rounded-full bg-emerald-400" />
          Live
        </span>
        <DeclareButton />
      </PageHeader>

      <div className="space-y-5 p-6">
        {error && (
          <div className="panel border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
            Could not reach the API at {api && "the backend"}. Is the backend running on port 8000? ({error})
          </div>
        )}

        {/* KPI cards */}
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-6">
          <StatCard label="Open incidents" value={stats ? String(stats.open) : "—"} sub={stats ? `${stats.total} total` : ""} />
          <StatCard
            label="SLA breaching"
            value={stats ? String(stats.open_breaching) : "—"}
            sub="open & over target"
            accent={stats && stats.open_breaching > 0 ? "rose" : "emerald"}
          />
          <StatCard label="MTTA" value={stats ? formatMinutes(stats.mtta_minutes) : "—"} sub="mean time to ack" />
          <StatCard label="MTTR" value={stats ? formatMinutes(stats.mttr_minutes) : "—"} sub="mean time to resolve" />
          <StatCard
            label="SLA compliance"
            value={stats?.sla_compliance != null ? `${stats.sla_compliance}%` : "—"}
            sub="resolved within target"
            accent="emerald"
          />
          <StatCard label="Resolved · 7d" value={stats ? String(stats.resolved_last_7d) : "—"} sub="last 7 days" />
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          <div className="lg:col-span-2">{stats && <TrendChart data={stats.trend} />}</div>

          {/* Severity mix */}
          <div className="panel p-4">
            <h3 className="mb-3 text-sm font-semibold text-zinc-200">Open by severity</h3>
            <div className="space-y-2.5">
              {(["SEV1", "SEV2", "SEV3", "SEV4"] as const).map((sev) => {
                const count = stats?.by_severity?.[sev] ?? 0;
                const total = stats ? Object.values(stats.by_severity).reduce((a, b) => a + b, 0) : 0;
                const pct = total ? (count / total) * 100 : 0;
                const m = SEVERITY_META[sev];
                return (
                  <div key={sev}>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <span className={m.text}>{sev}</span>
                      <span className="tabular-nums text-zinc-400">{count}</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-ink-500">
                      <div className={`h-full rounded-full ${m.dot}`} style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {/* Open incidents */}
          <div className="space-y-3 lg:col-span-2">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-zinc-200">Active incidents</h2>
              <a href="/incidents" className="text-xs text-brand hover:text-brand-glow">
                View all →
              </a>
            </div>
            <IncidentTable incidents={incidents} />
          </div>

          {/* Services */}
          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-zinc-200">Service status</h2>
            <div className="panel divide-y divide-line">
              {stats?.services.map((svc) => (
                <div key={svc.id} className="flex items-center justify-between px-4 py-3">
                  <div>
                    <div className="text-sm font-medium text-zinc-100">{svc.name}</div>
                    <div className="text-[11px] text-zinc-500">{svc.owner}</div>
                  </div>
                  <div className="text-right">
                    <ServiceStatusDot status={svc.status} />
                    {svc.open_incident_count > 0 && (
                      <div className="mt-0.5 text-[11px] text-zinc-500">
                        {svc.open_incident_count} open
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
