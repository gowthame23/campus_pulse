# Campus Pulse - FastAPI Backend

REST and WebSocket backend for the Campus Pulse multi-tenant complaint management platform. See the root `README.md` for full setup and deployment notes.

## Install API Dependencies

Use Python 3.11 (same version as Render and CI).

```bash
pip install -r requirements.txt
# Or for running tests:
pip install -r requirements-dev.txt
```

## Run the FastAPI Backend

```bash
cp .env.example .env   # configure fake dev credentials or DEMO_MODE=true locally
python run_api.py
```

Open Swagger UI at `http://127.0.0.1:8000/docs`. Leave `DATABASE_URL` unset to use local SQLite files (`storage/campus_pulse.db`, auto-created on first start), or set `DATABASE_URL=postgresql://...` to use PostgreSQL via `storage/db_engine.py`.

## Automated Test Execution

```bash
# Run from Backend/ on SQLite:
PYTHONPATH=. python -m pytest tests -q

# Or against a local PostgreSQL 16 test DB (warning: test run drops all non-system schemas):
DATABASE_URL=postgresql://postgres:pgtest@127.0.0.1:55432/campuspulse PYTHONPATH=. python -m pytest tests -q
```

## Backend Architecture

- `storage/db_engine.py`: Dual-engine SQLite/PostgreSQL adapter (schema-per-tenant on Postgres, file-per-tenant on SQLite).
- `storage/sqlite_repository.py` & `storage/migrations.py`: Persistence layer and idempotent startup schema/migrations.
- `models/`: Domain entities (`Complaint`, `User`, `Department`, `Location`, roles).
- `services/`: Business logic (complaint routing, SLA escalation, auth/sessions, backups, analytics, scheduler).
- `api/schemas.py` & `api/schema_parts/`: Pydantic v2 request/response validation.
- `api/security.py`: Salted PBKDF2 hashing, SHA-256 session tokens, WebSocket tickets, role guards.
- `api/dependencies.py`: Shared service dependency injection and env loading.
- `api/routers/`: FastAPI REST and WebSocket endpoints.
