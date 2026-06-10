"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

interface Msg {
  role: "user" | "assistant";
  content: string;
}

export function ChatPanel({
  incidentId,
  aiEnabled,
  presets = [],
  height = "h-[28rem]",
  model,
}: {
  incidentId?: number;
  aiEnabled: boolean;
  presets?: string[];
  height?: string;
  model?: string;
}) {
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  async function send(text: string) {
    if (!text.trim() || streaming || !aiEnabled) return;
    const history: Msg[] = [...messages, { role: "user", content: text }];
    setMessages([...history, { role: "assistant", content: "" }]);
    setInput("");
    setStreaming(true);
    setError(null);

    try {
      const res = await fetch(api.chatUrl(), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: history.map((m) => ({ role: m.role, content: m.content })),
          incident_id: incidentId,
        }),
      });
      if (!res.ok || !res.body) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Request failed (${res.status})`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let assistant = "";

      const flush = (chunk: string) => {
        assistant += chunk;
        setMessages((prev) => {
          const next = [...prev];
          next[next.length - 1] = { role: "assistant", content: assistant };
          return next;
        });
      };

      // eslint-disable-next-line no-constant-condition
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";
        for (const part of parts) {
          const line = part.trim();
          if (!line.startsWith("data:")) continue;
          try {
            const obj = JSON.parse(line.slice(5).trim());
            if (obj.text) flush(obj.text);
            if (obj.error) setError(obj.error);
          } catch {
            /* ignore malformed chunk */
          }
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setStreaming(false);
    }
  }

  return (
    <div className="panel flex flex-col overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-brand" />
          <span className="text-sm font-semibold text-zinc-100">OTA Copilot</span>
          {model && <span className="font-mono text-[10px] text-zinc-500">{model}</span>}
        </div>
        {incidentId && (
          <span className="text-[11px] text-zinc-500">scoped to INC-{String(incidentId).padStart(4, "0")}</span>
        )}
      </div>

      <div ref={scrollRef} className={`flex-1 space-y-3 overflow-y-auto p-4 ${height}`}>
        {messages.length === 0 && (
          <div className="text-sm text-zinc-500">
            {aiEnabled
              ? "Ask the copilot to triage, suggest mitigations, or draft a status-page update."
              : "AI is disabled. Set ANTHROPIC_API_KEY in backend/.env to enable the copilot."}
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2 text-sm leading-relaxed ${
                m.role === "user"
                  ? "bg-brand/15 text-brand-glow"
                  : "bg-ink-600 text-zinc-100"
              }`}
            >
              {m.content || (streaming && i === messages.length - 1 ? "…" : "")}
            </div>
          </div>
        ))}
        {error && (
          <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
            {error}
          </div>
        )}
      </div>

      {presets.length > 0 && messages.length === 0 && aiEnabled && (
        <div className="flex flex-wrap gap-2 border-t border-line px-4 py-2.5">
          {presets.map((p) => (
            <button key={p} onClick={() => send(p)} className="btn-ghost px-2.5 py-1 text-xs">
              {p}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex items-center gap-2 border-t border-line p-3"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={aiEnabled ? "Message the copilot…" : "AI disabled"}
          disabled={!aiEnabled || streaming}
          className="input"
        />
        <button type="submit" disabled={!aiEnabled || streaming || !input.trim()} className="btn-primary">
          {streaming ? "…" : "Send"}
        </button>
      </form>
    </div>
  );
}
