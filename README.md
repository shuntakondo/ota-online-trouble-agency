# OTA — Online Trouble Agency

**An incident-response operations platform with built-in AI.** OTA is a full-stack
"mission control" for an online trouble agency — the desk that watches services,
declares incidents, drives them to resolution against SLAs, and learns from them.
It pairs a classic incident-management workflow with an AI copilot for triage,
real-time assistance, and blameless postmortems — running on a **pluggable AI
provider that defaults to a free, local LLM via [Ollama](https://ollama.com)**
(no API key, $0) and switches to Groq / OpenRouter / Gemini or Claude with one env var.

<p align="center">
  <img src="docs/screenshots/dashboard.png" alt="OTA operations dashboard" width="100%">
</p>

<p align="center">
  <em>FastAPI · Next.js 14 · PostgreSQL · SQLAlchemy (async) · Ollama (local LLM) · Tailwind CSS</em>
</p>

---

## Table of contents

- [Why OTA](#why-ota)
- [What a real trouble agency needs — and where AI helps](#what-a-real-trouble-agency-needs--and-where-ai-helps)
- [Features](#features)
- [Screenshots](#screenshots)
- [Architecture](#architecture)
- [Quickstart](#quickstart)
- [AI features (free, local, pluggable)](#ai-features-free-local-pluggable)
- [API reference](#api-reference)
- [Data model](#data-model)
- [Roadmap](#roadmap)
- [Project structure](#project-structure)
- [License](#license)

---

## Why OTA

An **online trouble agency** is the team (and the tooling) that keeps a product
healthy: it detects problems, coordinates the humans who fix them, communicates
to customers, and turns every outage into a lesson. Tools like PagerDuty,
Opsgenie, Statuspage, and incident.io each own a slice of that. OTA is a compact,
self-contained take on the whole loop — **detect → triage → coordinate → resolve →
learn** — with AI woven into the parts that are slow and repetitive for on-call
engineers.

It's built as a portfolio project to demonstrate:

- A realistic incident-management **domain model** (severities, SLAs, lifecycle, services).
- **Operational metrics** that matter: MTTA, MTTR, SLA compliance, breach tracking.
- A clean, typed **FastAPI + Next.js** architecture that scales from SQLite to Postgres.
- **Practical LLM integration** — structured outputs, streaming, and grounded context —
  rather than a chatbot bolted on the side.

---

## What a real trouble agency needs — and where AI helps

This table maps the capabilities a real incident desk relies on to what OTA
implements today, and how AI improves each one.

| Capability (real-world) | In OTA | How AI improves it |
| --- | --- | --- |
| **Intake & triage** — classify severity, category, owner | ✅ Incident intake + lifecycle | **AI triage** proposes severity, category, summary, first actions, and root causes (structured output) |
| **Severity & priority** — SEV1–SEV4 with different urgency | ✅ SEV1–SEV4 with per-severity SLAs | AI suggests the severity from the raw report so humans aren't guessing |
| **SLA management** — response/resolution targets, breach alerts | ✅ Ack/resolve targets, breach + at-risk states | (Roadmap) predict breaches before they happen |
| **On-call & assignment** — route to the right responder | ✅ Assignee + acknowledgement tracking | (Roadmap) AI auto-routing by service/category |
| **Collaboration** — a shared timeline of what happened | ✅ Append-only timeline of every action | AI notes are first-class timeline entries |
| **Service / status awareness** — what's impacted | ✅ Service catalog with live status | — |
| **Knowledge reuse** — "have we seen this before?" | ✅ Similar-incident detection | (Roadmap) embeddings-based semantic match |
| **Customer comms** — status-page & email updates | ⚙️ Via the copilot | **AI copilot** drafts status-page updates and customer emails on demand |
| **Postmortems** — blameless write-ups, action items | ✅ Stored postmortems | **AI postmortem** drafts a full blameless report from the timeline |
| **Metrics & reporting** — MTTA, MTTR, SLA compliance | ✅ Live dashboard | — |
| **Operator assistance** — a second brain during an incident | ✅ Scoped copilot per incident | **AI copilot** grounded in the incident's context, streaming |

Legend: ✅ implemented · ⚙️ partial · (Roadmap) planned, see [Roadmap](#roadmap).

---

## Features

### Incident management
- **Lifecycle workflow:** `triage → investigating → identified → monitoring → resolved → closed`.
- **Severity model:** SEV1 (outage/data loss) → SEV4 (cosmetic), each with its own SLA.
- **SLA engine:** per-severity acknowledge & resolve targets, with `on track / at risk / breached / met` states and live countdown.
- **Operational metrics:** MTTA, MTTR, SLA compliance %, open-breaching count, 14-day volume trend.
- **Append-only timeline:** comments, status/severity changes, assignments, and AI notes — one source of truth.
- **Service catalog:** components with `operational / degraded / partial / major outage` status and open-incident counts.
- **Similar-incident detection:** lightweight title/tag/service similarity to surface prior context (no external calls).

### AI (free & local by default)
- **Pluggable provider** — defaults to a free local LLM via **Ollama** (no key, $0); switch to Groq / OpenRouter / Gemini (OpenAI-compatible) or Claude with one env var.
- **AI triage** — structured severity, category, summary, suggested actions, and likely root causes.
- **AI copilot** — a streaming assistant, optionally scoped to a single incident's context.
- **AI postmortems** — a blameless Markdown postmortem drafted from the incident timeline.

### Engineering
- **Async FastAPI** backend, **Next.js 14 App Router** frontend, fully typed end to end.
- **SQLite by default** (zero setup) and **Postgres-ready** via a single env var.
- **Docker Compose** for the full stack, **Makefile** for common tasks.
- **Graceful AI degradation** — every non-AI feature works without an API key.

---

## Screenshots

| Operations dashboard | Incident detail |
| --- | --- |
| ![Dashboard](docs/screenshots/dashboard.png) | ![Incident detail](docs/screenshots/incident-detail.png) |

| Declare incident + AI triage | AI Copilot |
| --- | --- |
| ![Declare](docs/screenshots/declare.png) | ![Copilot](docs/screenshots/copilot.png) |

| Incident list | AI postmortem |
| --- | --- |
| ![Incidents](docs/screenshots/incidents.png) | ![Postmortem](docs/screenshots/postmortem.png) |

---

## Architecture

```
┌──────────────────────────┐      HTTP / SSE      ┌───────────────────────────┐
│  Next.js 14 (App Router)  │ ───────────────────▶ │  FastAPI (async)          │
│  Tailwind · TypeScript    │   /api/* + /ai/chat  │  SQLAlchemy 2.0 (async)   │
│  Dashboard · Incidents    │ ◀─────────────────── │  SLA engine · metrics     │
│  Copilot (streaming)      │     JSON / stream    │  Pydantic v2 schemas      │
└──────────────────────────┘                      └───────────┬───────────────┘
                                                              │
                                            ┌─────────────────┴───────────────┐
                                            │                                 │
                                   ┌────────▼────────┐               ┌────────▼─────────┐
                                   │  PostgreSQL      │               │  AI provider     │
                                   │  (or SQLite)     │               │  Ollama (local)  │
                                   │                  │               │  · OpenAI-compat │
                                   │                  │               │  · Anthropic     │
                                   └─────────────────┘               └──────────────────┘
```

- The frontend talks only to the backend over a small JSON API plus one
  Server-Sent-Events stream for the copilot.
- AI calls are isolated in `backend/app/ai.py`; the API key never reaches the browser.
- Swapping SQLite for Postgres is a one-line `DATABASE_URL` change — no code edits.

---

## Quickstart

### Option A — local (SQLite, zero config)

**Backend** (Python 3.9+):

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # AI defaults to free local Ollama (see AI features)
uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (`/docs` for interactive OpenAPI).
On first run it creates the database and seeds realistic demo incidents.

**Frontend** (Node 18+), in a second terminal:

```bash
cd frontend
npm install
cp .env.example .env.local     # defaults to http://127.0.0.1:8000
npm run dev
```

Open `http://localhost:3000`.

### Option B — Docker (Postgres)

```bash
docker compose up --build
```

This starts **Postgres + backend + frontend**. Frontend on `:3000`, API on `:8000`.
The backend reaches the host's Ollama for AI by default; or export a cloud provider
(`AI_PROVIDER=openai OPENAI_BASE_URL=… OPENAI_API_KEY=…`) before `up`.

> Helper targets are in the `Makefile`: `make install`, `make backend`, `make frontend`, `make up`.

---

## AI features (free, local, pluggable)

AI runs out of the box with **no API key and no cost** using a local model via
[Ollama](https://ollama.com). It's also **optional** — when the provider is
unreachable the triage/copilot/postmortem endpoints return a clear `503` and the
UI shows a hint, while every other feature keeps working.

### Providers — choose with `AI_PROVIDER`

| `AI_PROVIDER` | Cost | Setup |
| --- | --- | --- |
| `ollama` (default) | **Free, local** | `ollama pull llama3.2 && ollama serve` — no key |
| `openai` | Free tiers available | `OPENAI_BASE_URL` + `OPENAI_API_KEY` + `OPENAI_MODEL` (Groq, OpenRouter, Gemini, …) |
| `anthropic` | Paid | `ANTHROPIC_API_KEY` + `ANTHROPIC_MODEL` |

### Run it free in 30 seconds (Ollama)

```bash
# install Ollama from https://ollama.com, then:
ollama pull llama3.2          # ~2 GB
# the backend defaults to AI_PROVIDER=ollama — just start it. Done. $0.
```

All AI code lives in [`backend/app/ai.py`](backend/app/ai.py).

| Feature | Technique | Endpoint |
| --- | --- | --- |
| **Triage** | JSON-constrained output → validated severity/category/actions | `POST /api/ai/triage`, `POST /api/incidents/{id}/triage` |
| **Copilot** | Streaming (SSE) with a system prompt + optional per-incident context | `POST /api/ai/chat` |
| **Postmortem** | Long-form generation rendered as Markdown | `POST /api/incidents/{id}/postmortem` |

Design choices worth noting:
- **One abstraction, many providers** — Ollama and every free OpenAI-compatible API share a single code path; Claude is supported too.
- **JSON-constrained triage** is safe to consume programmatically — no fragile prompt-parsing.
- **Grounding:** the copilot gets the incident reference, status, impact, and recent timeline so answers are specific, not generic.
- **Isolation:** any API key stays server-side; the browser only ever sees the streamed text.

---

## API reference

Base URL: `http://localhost:8000`. Full interactive docs at `/docs`.

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Health + AI status |
| `GET` | `/api/stats` | Dashboard metrics (MTTA, MTTR, SLA, trend, services) |
| `GET` | `/api/incidents` | List incidents (`status`, `severity`, `service_id`, `open_only`, `search`) |
| `POST` | `/api/incidents` | Create an incident (`auto_triage` optional) |
| `GET` | `/api/incidents/{id}` | Incident detail (timeline + similar) |
| `PATCH` | `/api/incidents/{id}` | Update status/severity/assignee/… (writes timeline events) |
| `POST` | `/api/incidents/{id}/comments` | Add a timeline note |
| `POST` | `/api/incidents/{id}/triage` | Run AI triage and store it |
| `POST` | `/api/incidents/{id}/postmortem` | Generate & store an AI postmortem |
| `GET` | `/api/services` | Service catalog with open-incident counts |
| `POST` | `/api/services` | Create a service |
| `GET` | `/api/ai/status` | Whether AI is enabled + model id |
| `POST` | `/api/ai/triage` | Ad-hoc triage preview (no persistence) |
| `POST` | `/api/ai/chat` | Streaming copilot (SSE) |

---

## Data model

```
Service 1───* Incident 1───* TimelineEvent
```

- **Service** — name, description, status, owner.
- **Incident** — title, description, impact, severity, status, source, service,
  assignee, reporter, tags, `ai_triage` (JSON), `postmortem` (text), and the
  timestamps that drive SLA math (`created/acknowledged/resolved`).
- **TimelineEvent** — append-only feed: `created`, `comment`, `status_change`,
  `severity_change`, `assignment`, `ai_triage`, `resolved`, `postmortem`.

SLA targets live in [`backend/app/sla.py`](backend/app/sla.py) and are computed,
not stored — so changing a target reprices every incident instantly.

---

## Roadmap

Concrete next steps that map to how a real agency would mature this platform —
several are natural AI extensions:

- **Predictive SLA** — warn before a breach using elapsed-time + historical resolve-time distributions.
- **Semantic similar-incidents** — replace string similarity with embeddings for true "have we seen this?" recall.
- **AI auto-routing** — suggest the on-call owner from service + category + history.
- **Alert ingestion** — webhooks from Datadog/Prometheus/Sentry that open incidents automatically (with `auto_triage`).
- **Status page** — a public, customer-facing page driven by service status + active incidents.
- **Real-time updates** — push timeline/metric changes over WebSocket instead of refetching.
- **Auth & audit** — roles (responder/commander/observer) and an immutable audit log.
- **Alembic migrations** — replace `create_all` for production schema management.
- **On-call schedules & escalation** — rotations, escalation policies, and paging.

---

## Project structure

```
ota-online-trouble-agency/
├── backend/                 # FastAPI + SQLAlchemy (async)
│   ├── app/
│   │   ├── main.py          # app factory, lifespan (create tables + seed)
│   │   ├── models.py        # ORM models + domain enums
│   │   ├── schemas.py       # Pydantic v2 request/response models
│   │   ├── crud.py          # business logic, transitions, metrics
│   │   ├── sla.py           # SLA targets + breach math
│   │   ├── ai.py            # pluggable AI: triage / copilot / postmortem
│   │   ├── seed.py          # deterministic demo data
│   │   └── routers/         # incidents, services, stats, ai
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # Next.js 14 (App Router) + Tailwind
│   ├── app/                 # dashboard, incidents, detail, new, assistant
│   ├── components/          # table, timeline, badges, chat, charts
│   ├── lib/                 # typed API client, types, formatters
│   └── Dockerfile
├── scripts/                 # Playwright screenshot tooling
├── docs/screenshots/        # README images
├── docker-compose.yml       # Postgres + backend + frontend
└── Makefile
```

---

## License

[MIT](LICENSE) © 2026 Shunta Kondo

> Built as a portfolio project. Incident data shown in screenshots is fictional demo data.
