"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import type { IncidentDetail, IncidentStatus, Severity } from "@/lib/types";
import { SeverityBadge, SlaBadge, StatusBadge } from "@/components/Badges";
import { ChatPanel } from "@/components/ChatPanel";
import { Timeline } from "@/components/Timeline";
import {
  STATUS_FLOW,
  formatDateTime,
  formatMinutes,
  relativeTime,
} from "@/lib/format";

export default function IncidentDetailPage() {
  const params = useParams();
  const id = params.id as string;

  const [incident, setIncident] = useState<IncidentDetail | null>(null);
  const [aiEnabled, setAiEnabled] = useState(false);
  const [aiModel, setAiModel] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [comment, setComment] = useState("");
  const [busy, setBusy] = useState(false);
  const [postmortemLoading, setPostmortemLoading] = useState(false);

  const refresh = useCallback(() => {
    api.getIncident(id).then(setIncident).catch((e) => setError(e.message));
  }, [id]);

  useEffect(() => {
    refresh();
    api
      .aiStatus()
      .then((s) => {
        setAiEnabled(s.enabled);
        setAiModel(s.model);
      })
      .catch(() => setAiEnabled(false));
  }, [refresh]);

  async function patch(payload: Record<string, unknown>) {
    setBusy(true);
    try {
      const updated = await api.updateIncident(id, payload);
      setIncident(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed");
    } finally {
      setBusy(false);
    }
  }

  async function submitComment() {
    if (!comment.trim()) return;
    setBusy(true);
    try {
      await api.addComment(id, comment);
      setComment("");
      refresh();
    } finally {
      setBusy(false);
    }
  }

  async function runTriage() {
    setBusy(true);
    try {
      const updated = await api.triageIncident(id);
      setIncident(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Triage failed");
    } finally {
      setBusy(false);
    }
  }

  async function runPostmortem() {
    setPostmortemLoading(true);
    try {
      await api.generatePostmortem(id);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Postmortem failed");
    } finally {
      setPostmortemLoading(false);
    }
  }

  if (error && !incident) {
    return (
      <div className="p-6">
        <div className="panel border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">{error}</div>
      </div>
    );
  }
  if (!incident) {
    return <div className="p-6 text-sm text-zinc-500">Loading incident…</div>;
  }

  const triage = incident.ai_triage;

  return (
    <div>
      {/* Header */}
      <div className="border-b border-line bg-ink-800/60 px-6 py-5">
        <Link href="/incidents" className="text-xs text-zinc-500 hover:text-zinc-300">
          ← Incidents
        </Link>
        <div className="mt-2 flex flex-wrap items-center gap-3">
          <span className="font-mono text-sm text-zinc-500">{incident.reference}</span>
          <SeverityBadge severity={incident.severity} />
          <StatusBadge status={incident.status} />
          {incident.is_open && <SlaBadge sla={incident.sla} />}
        </div>
        <h1 className="mt-2 text-xl font-semibold text-white">{incident.title}</h1>
      </div>

      <div className="grid grid-cols-1 gap-5 p-6 lg:grid-cols-3">
        {/* Main column */}
        <div className="space-y-5 lg:col-span-2">
          <div className="panel p-5">
            <h3 className="label">Description</h3>
            <p className="text-sm leading-relaxed text-zinc-200">
              {incident.description || "No description provided."}
            </p>
            {incident.impact && (
              <>
                <h3 className="label mt-4">Customer impact</h3>
                <p className="text-sm leading-relaxed text-zinc-200">{incident.impact}</p>
              </>
            )}
            {incident.tags.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-1.5">
                {incident.tags.map((t) => (
                  <span key={t} className="rounded bg-ink-600 px-2 py-0.5 font-mono text-[11px] text-zinc-400">
                    #{t}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* AI triage */}
          <div className="panel p-5">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-brand" />
                <h3 className="text-sm font-semibold text-zinc-100">AI triage</h3>
                {aiModel && <span className="font-mono text-[10px] text-zinc-500">{aiModel}</span>}
              </div>
              <button onClick={runTriage} disabled={!aiEnabled || busy} className="btn-ghost px-2.5 py-1 text-xs">
                {triage ? "Re-run" : "Run triage"}
              </button>
            </div>
            {!triage ? (
              <p className="text-sm text-zinc-500">
                {aiEnabled
                  ? "Run AI triage to classify severity, summarize, and propose first-responder actions."
                  : "Set ANTHROPIC_API_KEY to enable AI triage."}
              </p>
            ) : (
              <div className="space-y-3 text-sm">
                <div className="flex items-center gap-2">
                  <SeverityBadge severity={triage.severity} />
                  <span className="rounded bg-ink-600 px-2 py-0.5 text-xs text-zinc-300">{triage.category}</span>
                  <span className="ml-auto text-xs text-zinc-500">{Math.round(triage.confidence * 100)}% conf.</span>
                </div>
                <p className="text-zinc-200">{triage.summary}</p>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div>
                    <div className="label">Suggested actions</div>
                    <ul className="list-disc space-y-1 pl-4 text-zinc-300">
                      {triage.suggested_actions.map((a, i) => <li key={i}>{a}</li>)}
                    </ul>
                  </div>
                  {triage.likely_root_causes.length > 0 && (
                    <div>
                      <div className="label">Likely root causes</div>
                      <ul className="list-disc space-y-1 pl-4 text-zinc-300">
                        {triage.likely_root_causes.map((a, i) => <li key={i}>{a}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>

          {/* Timeline + comment */}
          <div className="panel p-5">
            <h3 className="mb-4 text-sm font-semibold text-zinc-100">Timeline</h3>
            <Timeline events={incident.events} />
            <div className="mt-5 flex items-center gap-2 border-t border-line pt-4">
              <input
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && submitComment()}
                placeholder="Add a note to the timeline…"
                className="input"
              />
              <button onClick={submitComment} disabled={busy || !comment.trim()} className="btn-primary">
                Post
              </button>
            </div>
          </div>

          {/* Postmortem */}
          {(incident.status === "resolved" || incident.status === "closed" || incident.postmortem) && (
            <div className="panel p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-zinc-100">Postmortem</h3>
                <button onClick={runPostmortem} disabled={!aiEnabled || postmortemLoading} className="btn-ghost px-2.5 py-1 text-xs">
                  {postmortemLoading ? "Drafting…" : incident.postmortem ? "Regenerate" : "✦ Generate draft"}
                </button>
              </div>
              {incident.postmortem ? (
                <pre className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-zinc-200">
                  {incident.postmortem}
                </pre>
              ) : (
                <p className="text-sm text-zinc-500">
                  {aiEnabled
                    ? "Generate a blameless postmortem draft from the incident timeline."
                    : "Set ANTHROPIC_API_KEY to generate postmortems."}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Side column */}
        <div className="space-y-5">
          {/* Controls */}
          <div className="panel space-y-3 p-5">
            <h3 className="text-sm font-semibold text-zinc-100">Manage</h3>
            <div>
              <label className="label">Status</label>
              <select
                value={incident.status}
                onChange={(e) => patch({ status: e.target.value as IncidentStatus })}
                disabled={busy}
                className="input"
              >
                {STATUS_FLOW.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Severity</label>
              <select
                value={incident.severity}
                onChange={(e) => patch({ severity: e.target.value as Severity })}
                disabled={busy}
                className="input"
              >
                {(["SEV1", "SEV2", "SEV3", "SEV4"] as const).map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
            <AssigneeEditor current={incident.assignee} onSave={(v) => patch({ assignee: v })} busy={busy} />
          </div>

          {/* Metadata */}
          <div className="panel space-y-2.5 p-5 text-sm">
            <Meta label="Service" value={incident.service?.name ?? "—"} />
            <Meta label="Source" value={incident.source} />
            <Meta label="Reporter" value={incident.reporter ?? "—"} />
            <Meta label="Opened" value={`${formatDateTime(incident.created_at)} · ${relativeTime(incident.created_at)}`} />
            <Meta label="Acknowledged" value={incident.acknowledged_at ? formatDateTime(incident.acknowledged_at) : "—"} />
            <Meta label="Resolved" value={incident.resolved_at ? formatDateTime(incident.resolved_at) : "—"} />
            <div className="border-t border-line pt-2.5">
              <Meta label="Time to ack" value={formatMinutes(incident.time_to_acknowledge_minutes)} />
              <Meta label="Time to resolve" value={formatMinutes(incident.time_to_resolve_minutes)} />
              <Meta
                label={`SLA budget (${formatMinutes(incident.sla.target_minutes)})`}
                value={
                  incident.sla.breached
                    ? `over by ${formatMinutes(Math.abs(incident.sla.remaining_minutes))}`
                    : `${formatMinutes(incident.sla.remaining_minutes)} left`
                }
              />
            </div>
          </div>

          {/* Similar incidents */}
          {incident.similar.length > 0 && (
            <div className="panel p-5">
              <h3 className="mb-3 text-sm font-semibold text-zinc-100">Similar past incidents</h3>
              <div className="space-y-2">
                {incident.similar.map((s) => (
                  <Link key={s.id} href={`/incidents/${s.id}`} className="block rounded-lg border border-line bg-ink-600/40 px-3 py-2 hover:bg-ink-600">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[11px] text-zinc-500">{s.reference}</span>
                      <span className="text-[11px] text-zinc-500">{Math.round(s.score * 100)}% match</span>
                    </div>
                    <div className="truncate text-sm text-zinc-200">{s.title}</div>
                  </Link>
                ))}
              </div>
            </div>
          )}

          {/* Scoped copilot */}
          <ChatPanel
            incidentId={incident.id}
            aiEnabled={aiEnabled}
            height="h-72"
            model={aiModel}
            presets={["Suggest next steps", "Draft a status-page update"]}
          />
        </div>
      </div>
    </div>
  );
}

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-xs text-zinc-500">{label}</span>
      <span className="text-right text-zinc-200">{value}</span>
    </div>
  );
}

function AssigneeEditor({
  current,
  onSave,
  busy,
}: {
  current?: string | null;
  onSave: (value: string) => void;
  busy: boolean;
}) {
  const [value, setValue] = useState(current ?? "");
  useEffect(() => setValue(current ?? ""), [current]);
  return (
    <div>
      <label className="label">Assignee</label>
      <div className="flex gap-2">
        <input value={value} onChange={(e) => setValue(e.target.value)} placeholder="Unassigned" className="input" />
        <button onClick={() => onSave(value)} disabled={busy || value === (current ?? "")} className="btn-ghost">
          Save
        </button>
      </div>
    </div>
  );
}
