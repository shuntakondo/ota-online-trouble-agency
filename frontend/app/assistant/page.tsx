"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { PageHeader } from "@/components/PageHeader";
import { ChatPanel } from "@/components/ChatPanel";

const PRESETS = [
  "Summarize our current open incidents and what to prioritize",
  "Draft a status-page update for intermittent 502s on the API gateway",
  "What's a runbook for a database CPU spike at peak?",
  "Write a customer email for delayed order-confirmation emails",
];

export default function AssistantPage() {
  const [aiEnabled, setAiEnabled] = useState(false);
  const [model, setModel] = useState("");

  useEffect(() => {
    api
      .aiStatus()
      .then((s) => {
        setAiEnabled(s.enabled);
        setModel(s.model);
      })
      .catch(() => setAiEnabled(false));
  }, []);

  return (
    <div>
      <PageHeader
        title="AI Copilot"
        subtitle={`Incident-response assistant${model ? ` powered by ${model}` : ""}.`}
      />
      <div className="mx-auto max-w-3xl p-6">
        {!aiEnabled && (
          <div className="panel mb-4 border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
            The copilot is offline. Set <code className="font-mono">ANTHROPIC_API_KEY</code> in{" "}
            <code className="font-mono">backend/.env</code> and restart the backend to enable it.
            The rest of the platform works without it.
          </div>
        )}
        <ChatPanel aiEnabled={aiEnabled} presets={PRESETS} height="h-[30rem]" model={model} />
      </div>
    </div>
  );
}
