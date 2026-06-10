"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/", label: "Dashboard", icon: "grid" },
  { href: "/incidents", label: "Incidents", icon: "alert" },
  { href: "/new", label: "Declare incident", icon: "plus" },
  { href: "/assistant", label: "AI Copilot", icon: "spark" },
];

function Icon({ name }: { name: string }) {
  const common = "h-4.5 w-4.5";
  switch (name) {
    case "grid":
      return (
        <svg className={common} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <rect x="3" y="3" width="7" height="7" rx="1.5" /><rect x="14" y="3" width="7" height="7" rx="1.5" />
          <rect x="3" y="14" width="7" height="7" rx="1.5" /><rect x="14" y="14" width="7" height="7" rx="1.5" />
        </svg>
      );
    case "alert":
      return (
        <svg className={common} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M12 9v4M12 17h.01M10.3 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.7 3.86a2 2 0 0 0-3.42 0Z" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case "plus":
      return (
        <svg className={common} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M12 5v14M5 12h14" strokeLinecap="round" />
        </svg>
      );
    case "spark":
      return (
        <svg className={common} width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
          <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1" strokeLinecap="round" />
          <circle cx="12" cy="12" r="3.2" />
        </svg>
      );
    default:
      return null;
  }
}

export function Sidebar() {
  const pathname = usePathname();
  const isActive = (href: string) =>
    href === "/" ? pathname === "/" : pathname.startsWith(href);

  return (
    <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-line bg-ink-800 px-3 py-5 md:flex">
      <div className="flex items-center gap-2.5 px-2">
        <span className="relative flex h-8 w-8 items-center justify-center rounded-lg bg-brand/15 text-brand">
          <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 animate-pulseDot rounded-full bg-brand" />
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 2 4 6v6c0 5 3.4 7.7 8 10 4.6-2.3 8-5 8-10V6l-8-4Z" strokeLinejoin="round" />
          </svg>
        </span>
        <div className="leading-tight">
          <div className="text-sm font-semibold text-white">OTA</div>
          <div className="text-[11px] text-zinc-400">Online Trouble Agency</div>
        </div>
      </div>

      <nav className="mt-7 flex flex-col gap-1">
        {NAV.map((item) => {
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-colors ${
                active
                  ? "bg-brand/10 text-brand"
                  : "text-zinc-400 hover:bg-ink-600 hover:text-zinc-100"
              }`}
            >
              <Icon name={item.icon} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="mt-auto rounded-lg border border-line bg-ink-700 p-3 text-[11px] leading-relaxed text-zinc-400">
        <div className="mb-1 font-medium text-zinc-300">On-call: 24/7</div>
        AI-assisted triage &amp; postmortems — pluggable provider (local Ollama by default).
      </div>
    </aside>
  );
}
