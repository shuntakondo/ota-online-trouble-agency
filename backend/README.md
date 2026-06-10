# OTA Backend (FastAPI)

Async FastAPI service for the Online Trouble Agency: incidents, SLA metrics, a
service catalog, and pluggable AI features (free local Ollama by default).

## Stack
- **FastAPI** + **Uvicorn** (async)
- **SQLAlchemy 2.0** async ORM — SQLite by default, Postgres via `DATABASE_URL`
- **Pydantic v2** schemas + `pydantic-settings`
- **Pluggable AI** — Ollama (default, local, free) · OpenAI-compatible (Groq/OpenRouter/Gemini) · Anthropic

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # AI defaults to free local Ollama (ollama pull llama3.2)
uvicorn app.main:app --reload --port 8000
```

- `http://localhost:8000/docs` — interactive OpenAPI
- Tables are created and demo data seeded automatically on first start.

## Configuration (`.env`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite+aiosqlite:///./ota.db` | DB connection. Postgres: `postgresql+asyncpg://user:pass@host:5432/db` |
| `AI_PROVIDER` | `ollama` | `ollama` (free/local) · `openai` (OpenAI-compatible) · `anthropic` |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Ollama endpoint |
| `OLLAMA_MODEL` | `llama3.2` | Local model id |
| `OPENAI_BASE_URL` · `OPENAI_API_KEY` · `OPENAI_MODEL` | _empty_ · _empty_ · `gpt-4o-mini` | OpenAI-compatible provider (Groq / OpenRouter / Gemini / …) |
| `ANTHROPIC_API_KEY` · `ANTHROPIC_MODEL` | _empty_ · `claude-opus-4-8` | Claude provider |
| `CORS_ORIGINS` | `http://localhost:3000,http://127.0.0.1:3000` | Allowed frontend origins |
| `SEED_ON_STARTUP` | `true` | Seed demo data if the DB is empty |

## Layout

```
app/
├── main.py        # app factory + lifespan (create tables, seed)
├── config.py      # settings (env / .env)
├── database.py    # async engine, session, Base
├── models.py      # ORM models + domain enums
├── schemas.py     # Pydantic v2 request/response models
├── sla.py         # SLA targets + breach calculations
├── crud.py        # business logic, transitions, metrics, similarity
├── ai.py          # pluggable AI: triage / copilot / postmortem
├── seed.py        # deterministic demo data
└── routers/       # incidents · services · stats · ai
```

## Notes
- `create_all` is used for zero-setup; use **Alembic** for production migrations.
- Metrics are computed in Python for clarity at demo scale; push aggregation into
  SQL for large datasets.
