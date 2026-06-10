# OTA Frontend (Next.js)

The "mission control" UI for the Online Trouble Agency — dashboard, incident
management, declare flow, and a streaming AI copilot.

## Stack
- **Next.js 14** (App Router) + **React 18** + **TypeScript**
- **Tailwind CSS** — custom dark "mission control" theme
- Typed API client, dependency-free charts, SSE streaming for the copilot

## Run

```bash
npm install
cp .env.example .env.local     # NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
npm run dev                    # http://localhost:3000
```

Production build:

```bash
npm run build && npm run start
```

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | Backend base URL (used by the browser) |

## Routes

| Route | Page |
| --- | --- |
| `/` | Operations dashboard (KPIs, trend, severity mix, services) |
| `/incidents` | Incident list with filters |
| `/incidents/[id]` | Incident detail — timeline, controls, SLA, similar, scoped copilot |
| `/new` | Declare an incident with live AI triage preview |
| `/assistant` | Global AI copilot (streaming) |

## Layout

```
app/            # routes (dashboard, incidents, detail, new, assistant)
components/      # Sidebar, IncidentTable, Timeline, Badges, ChatPanel, charts
lib/            # api client, types, formatters
```

The copilot reads a Server-Sent-Events stream from `POST /api/ai/chat`; all other
data is fetched from the JSON API. Every AI surface degrades gracefully when the
backend reports AI is disabled.
