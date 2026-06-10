"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import type { ServiceRead, Severity, TriageResult } from "@/lib/types";
import { PageHeader } from "@/components/PageHeader";
import { SeverityBadge } from "@/components/Badges";

export default function NewIncidentPage() {
  const router = useRouter();
  const [services, setServices] = useState<ServiceRead[]>([]);
  const [aiEnabled, setAiEnabled] = useState(false);
  const [aiModel, setAiModel] = useState("");

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [impact, setImpact] = useState("");
  const [severity, setSeverity] = useState<Severity>("SEV3");
  const [source, setSource] = useState("internal");
  const [serviceId, setServiceId] = useState<string>("");
  const [assignee, setAssignee] = useState("");
  const [reporter, setReporter] = useState("");
  const [tags, setTags] = useState("");

  const [triage, setTriage] = useState<TriageResult | null>(null);
  const [triaging, setTriaging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .aiStatus()
      .then((s) => {
        setAiEnabled(s.enabled);
        setAiModel(s.model);
      })
      .catch(() => setAiEnabled(false));
    api.listServices().then(setServices).catch(() => setServices([]));
  }, []);

  async function runTriage() {
    if (!title.trim()) {
      setError("Add a title before running triage.");
      return;
    }
    setTriaging(true);
    setError(null);
    try {
      const result = await api.triagePreview(title, description);
      setTriage(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Triage failed");
    } finally {
      setTriaging(false);
    }
  }

  async function submit() {
    if (!title.trim()) {
      setError("A title is required.");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      const created = await api.createIncident({
        title,
        description,
        impact,
        severity,
        source,
        service_id: serviceId ? Number(serviceId) : null,
        assignee: assignee || null,
        reporter: reporter || null,
        tags: tags.split(",").map((t) => t.trim()).filter(Boolean),
      });
      router.push(`/incidents/${created.id}`);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create incident");
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Declare incident" subtitle="Open a new incident and let AI propose a triage." />

      <div className="grid grid-cols-1 gap-5 p-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <div className="panel space-y-4 p-5">
            <div>
              <label className="label">Title</label>
              <input value={title} onChange={(e) => setTitle(e.target.value)} className="input" placeholder="Short, specific summary of the problem" />
            </div>
            <div>
              <label className="label">Description</label>
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} className="input resize-y" placeholder="What is happening, since when, and what signals do we have?" />
            </div>
            <div>
              <label className="label">Customer impact</label>
              <input value={impact} onChange={(e) => setImpact(e.target.value)} className="input" placeholder="Who is affected and how badly?" />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Severity</label>
                <select value={severity} onChange={(e) => setSeverity(e.target.value as Severity)} className="input">
                  <option value="SEV1">SEV1 — critical / outage</option>
                  <option value="SEV2">SEV2 — major degradation</option>
                  <option value="SEV3">SEV3 — minor / partial</option>
                  <option value="SEV4">SEV4 — low impact</option>
                </select>
              </div>
              <div>
                <label className="label">Source</label>
                <select value={source} onChange={(e) => setSource(e.target.value)} className="input">
                  <option value="monitoring">Monitoring</option>
                  <option value="customer">Customer</option>
                  <option value="internal">Internal</option>
                </select>
              </div>
              <div>
                <label className="label">Affected service</label>
                <select value={serviceId} onChange={(e) => setServiceId(e.target.value)} className="input">
                  <option value="">— none —</option>
                  {services.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Assignee</label>
                <input value={assignee} onChange={(e) => setAssignee(e.target.value)} className="input" placeholder="On-call engineer" />
              </div>
              <div>
                <label className="label">Reporter</label>
                <input value={reporter} onChange={(e) => setReporter(e.target.value)} className="input" placeholder="Who/what reported it" />
              </div>
              <div>
                <label className="label">Tags (comma-separated)</label>
                <input value={tags} onChange={(e) => setTags(e.target.value)} className="input" placeholder="api, 5xx, payments" />
              </div>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-300">
                {error}
              </div>
            )}

            <div className="flex items-center gap-3 pt-1">
              <button onClick={submit} disabled={submitting} className="btn-primary">
                {submitting ? "Creating…" : "Create incident"}
              </button>
              <button onClick={runTriage} disabled={!aiEnabled || triaging} className="btn-ghost">
                {triaging ? "Analyzing…" : "✦ Run AI triage"}
              </button>
              {!aiEnabled && <span className="text-xs text-zinc-500">AI triage needs ANTHROPIC_API_KEY</span>}
            </div>
          </div>
        </div>

        {/* AI triage panel */}
        <div className="space-y-4">
          <div className="panel p-5">
            <div className="mb-3 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-brand" />
              <h3 className="text-sm font-semibold text-zinc-100">AI triage</h3>
              {aiModel && <span className="font-mono text-[10px] text-zinc-500">{aiModel}</span>}
            </div>
            {!triage ? (
              <p className="text-sm text-zinc-500">
                Run AI triage to get a suggested severity, category, summary, first-responder actions,
                and likely root causes before you file.
              </p>
            ) : (
              <div className="space-y-3 text-sm">
                <div className="flex items-center gap-2">
                  <SeverityBadge severity={triage.severity} />
                  <span className="rounded bg-ink-600 px-2 py-0.5 text-xs text-zinc-300">{triage.category}</span>
                  <span className="ml-auto text-xs text-zinc-500">
                    {Math.round(triage.confidence * 100)}% conf.
                  </span>
                </div>
                <p className="text-zinc-200">{triage.summary}</p>
                <div>
                  <div className="label">Suggested actions</div>
                  <ul className="list-disc space-y-1 pl-4 text-zinc-300">
                    {triage.suggested_actions.map((a, i) => (
                      <li key={i}>{a}</li>
                    ))}
                  </ul>
                </div>
                {triage.likely_root_causes.length > 0 && (
                  <div>
                    <div className="label">Likely root causes</div>
                    <ul className="list-disc space-y-1 pl-4 text-zinc-300">
                      {triage.likely_root_causes.map((a, i) => (
                        <li key={i}>{a}</li>
                      ))}
                    </ul>
                  </div>
                )}
                <button onClick={() => setSeverity(triage.severity)} className="btn-ghost w-full text-xs">
                  Apply suggested severity ({triage.severity})
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
