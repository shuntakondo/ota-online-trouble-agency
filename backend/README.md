# OTA Backend (FastAPI)

Async FastAPI service for the Online Trouble Agency: incidents, SLA metrics, a
service catalog, and Claude Fable 5 AI features.

## Stack
- **FastAPI** + **Uvicorn** (async)
- **SQLAlchemy 2.0** async ORM — SQLite by default, Postgres via `DATABASE_URL`
- **Pydantic v2** schemas + `pydantic-settings`
- **anthropic** SDK — `claude-fable-5`

## Run

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # add ANTHROPIC_API_KEY to enable AI (optional)
uvicorn app.main:app --reload --port 8000
```

- `http://localhost:8000/docs` — interactive OpenAPI
- Tables are created and demo data seeded automatically on first start.

## Configuration (`.env`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite+aiosqlite:///./ota.db` | DB connection. Postgres: `postgresql+asyncpg://user:pass@host:5432/db` |
| `ANTHROPIC_API_KEY` | _(empty)_ | Enables AI features; without it they return `503` |
| `ANTHROPIC_MODEL` | `claude-fable-5` | Model id for triage/copilot/postmortem |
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
├── ai.py          # Claude Fable 5: triage / copilot / postmortem
├── seed.py        # deterministic demo data
└── routers/       # incidents · services · stats · ai
```

## Notes
- `create_all` is used for zero-setup; use **Alembic** for production migrations.
- Metrics are computed in Python for clarity at demo scale; push aggregation into
  SQL for large datasets.
