import type { TrendPoint } from "@/lib/types";

// Lightweight dependency-free bar chart: opened vs resolved over 14 days.
export function TrendChart({ data }: { data: TrendPoint[] }) {
  const max = Math.max(1, ...data.map((d) => Math.max(d.opened, d.resolved)));
  return (
    <div className="panel p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold text-zinc-200">Incident volume — last 14 days</h3>
        <div className="flex items-center gap-4 text-xs text-zinc-400">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-rose-400/80" /> Opened
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-sm bg-emerald-400/80" /> Resolved
          </span>
        </div>
      </div>
      <div className="flex h-28 items-end gap-1.5">
        {data.map((d) => (
          <div key={d.date} className="group flex flex-1 flex-col items-center gap-1">
            <div className="flex h-24 w-full items-end justify-center gap-0.5">
              <div
                className="w-1/2 max-w-[10px] rounded-t bg-rose-400/70 transition-all group-hover:bg-rose-400"
                style={{ height: `${(d.opened / max) * 100}%` }}
                title={`${d.opened} opened`}
              />
              <div
                className="w-1/2 max-w-[10px] rounded-t bg-emerald-400/70 transition-all group-hover:bg-emerald-400"
                style={{ height: `${(d.resolved / max) * 100}%` }}
                title={`${d.resolved} resolved`}
              />
            </div>
            <span className="text-[9px] text-zinc-600">{d.date.slice(5)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
