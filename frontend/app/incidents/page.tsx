"use client";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import type { Incident } from "@/lib/types";
import { DeclareButton, PageHeader } from "@/components/PageHeader";
import { IncidentTable } from "@/components/IncidentTable";
import { STATUS_FLOW } from "@/lib/format";

export default function IncidentsPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [severity, setSeverity] = useState("");
  const [openOnly, setOpenOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    api
      .listIncidents({ status, severity, open_only: openOnly })
      .then(setIncidents)
      .catch(() => setIncidents([]))
      .finally(() => setLoading(false));
  }, [status, severity, openOnly]);

  const filtered = useMemo(() => {
    if (!search) return incidents;
    const n = search.toLowerCase();
    return incidents.filter(
      (i) => i.title.toLowerCase().includes(n) || i.reference.toLowerCase().includes(n),
    );
  }, [incidents, search]);

  return (
    <div>
      <PageHeader title="Incidents" subtitle="Every incident across all services.">
        <DeclareButton />
      </PageHeader>

      <div className="space-y-4 p-6">
        <div className="flex flex-wrap items-center gap-2">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by title or INC-id…"
            className="input max-w-xs"
          />
          <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="input max-w-[10rem]">
            <option value="">All severities</option>
            <option value="SEV1">SEV1</option>
            <option value="SEV2">SEV2</option>
            <option value="SEV3">SEV3</option>
            <option value="SEV4">SEV4</option>
          </select>
          <select value={status} onChange={(e) => setStatus(e.target.value)} className="input max-w-[12rem]">
            <option value="">All statuses</option>
            {STATUS_FLOW.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-line bg-ink-700 px-3 py-2 text-sm text-zinc-300">
            <input
              type="checkbox"
              checked={openOnly}
              onChange={(e) => setOpenOnly(e.target.checked)}
              className="accent-brand"
            />
            Open only
          </label>
          <span className="ml-auto text-xs text-zinc-500">
            {loading ? "Loading…" : `${filtered.length} incident${filtered.length === 1 ? "" : "s"}`}
          </span>
        </div>

        <IncidentTable incidents={filtered} />
      </div>
    </div>
  );
}
