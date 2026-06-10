import { formatDateTime } from "@/lib/format";
import type { TimelineEvent, TimelineKind } from "@/lib/types";

const KIND_META: Record<TimelineKind, { dot: string; label: string }> = {
  created: { dot: "bg-zinc-400", label: "Opened" },
  comment: { dot: "bg-sky-400", label: "Comment" },
  status_change: { dot: "bg-violet-400", label: "Status" },
  severity_change: { dot: "bg-orange-400", label: "Severity" },
  assignment: { dot: "bg-cyan-400", label: "Assignment" },
  ai_triage: { dot: "bg-brand", label: "AI triage" },
  ai_note: { dot: "bg-brand", label: "AI note" },
  resolved: { dot: "bg-emerald-400", label: "Resolved" },
  postmortem: { dot: "bg-brand", label: "Postmortem" },
};

export function Timeline({ events }: { events: TimelineEvent[] }) {
  const ordered = [...events].reverse();
  return (
    <ol className="relative ml-1.5 space-y-4 border-l border-line pl-5">
      {ordered.map((e) => {
        const m = KIND_META[e.kind] ?? KIND_META.comment;
        return (
          <li key={e.id} className="relative">
            <span
              className={`absolute -left-[27px] top-1 h-2.5 w-2.5 rounded-full ring-4 ring-ink-700 ${m.dot}`}
            />
            <div className="flex flex-wrap items-center gap-2 text-xs text-zinc-500">
              <span className="font-medium text-zinc-300">{e.author}</span>
              <span className="rounded bg-ink-600 px-1.5 py-0.5 text-[10px] uppercase tracking-wide text-zinc-400">
                {m.label}
              </span>
              <span>{formatDateTime(e.created_at)}</span>
            </div>
            <p className="mt-1 text-sm text-zinc-200">{e.body}</p>
          </li>
        );
      })}
    </ol>
  );
}
