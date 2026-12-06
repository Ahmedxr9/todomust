<<<<<<< HEAD
# TodoMust

Monitoring and analytics for planned tasks: enter what you intend to do,
schedule concrete time blocks, get reminded, and see whether reality matched
the plan. Administrators manage accounts and operate the service.

This is a three-person, two-week MVP built with **OpenSpec**.

## Status

- [x] Project plan and architecture documented
- [x] OpenSpec proposals, specs, designs, and tasks for both implementation changes
- [x] `task-tracking-core` implemented (auth, users, tasks, schedule, audit, EN/RU)
- [x] `insights-and-admin` implemented (analytics, notifications, reports, contact, monitoring)
- [x] Backend tests (77), ruff, frontend build, and 3 Playwright flows pass locally
- [ ] Docker Compose / PostgreSQL / Mailhog smoke run (blocked locally: Docker daemon unavailable)
- [ ] Regenerate `frontend/openapi.json` and the orval client for the latest contact-topic and timezone API additions

## Current state

[docs/current-state.md](docs/current-state.md) is the verified snapshot: the
technology actually used, a module status matrix, the local runbook, API
surface, test evidence, and the checks that remain blocked (Docker/PostgreSQL/
Mailhog, GitHub Actions, contract refresh). Where this README and the code
differ, the current-state document wins.

## Stack

| Layer | Technology |
|---|---|
| API | Python 3.13, FastAPI, SQLAlchemy 2 (async), Alembic |
| Database | PostgreSQL 16 target; SQLite 3 local fallback and tests (`aiosqlite`) |
| Frontend | React 19, Vite 6, TypeScript 5.7, TanStack Query 5, React Router 7, Tailwind CSS 3, Recharts 2 |
| Auth | JWT access token + rotating httpOnly refresh cookie, argon2 |
| Localization | English and Russian (i18next + server message catalogs) |
| Email | aiosmtplib + Jinja2 templates; Mailhog in development |
| Analytics | On-demand SQL aggregates, timezone-aware summary, Recharts |
| Reports | CSV with UTF-8 BOM and spreadsheet-injection guard |
| Contract | FastAPI OpenAPI → orval + MSW; pages currently use the handwritten client in `src/lib/api.ts` |

## Features

- Task and session tracking: plan what to do, then schedule concrete time blocks.
- Reminders: one notification per planned session, rescheduled on move and cancelled on delete.
- In-app inbox with unread badge, mark-one/mark-all read, and per-user email preferences.
- Analytics: today/week totals, streak, daily completion trend, category split, planned vs actual minutes.
- Reports: CSV exports for tasks and sessions, localized headers, and export history.
- Admin: users, roles, status, password reset, task access, audit log, usage metrics, system health.
- Contact inbox with `PROBLEM` / `QUESTION` / `FEEDBACK` / `GENERAL` topics, New/Read/Replied filters, counts, unread nav badge, and reply tracking.
- Public contact form with topic selection, validation, and an in-process rate limit.
- Admin center on the dashboard with inbox topic counts and `/health` status.
- English and Russian UI and server messages; `/health` reports API and database status.

## Quick start with Docker

Requires a running Docker daemon.

```bash
cp .env.example .env
docker compose up --build
```

- Web: http://localhost:5173
- API docs: http://localhost:8000/docs
- Mailhog: http://localhost:8025

The API container runs `alembic upgrade head` and `python -m app.seed` on start.
Seed accounts (override with `ADMIN_*` / `DEMO_*` in `.env`):

| Role | Email | Password |
|---|---|---|
| Admin | `admin@todomust.dev` | `admin12345` |
| User | `demo@todomust.dev` | `demo12345` |

## Local development

### API

Two database options are supported.

**PostgreSQL via Docker** (target stack):

```bash
docker compose up -d db
```

**SQLite fallback** (verified locally, no Docker):

```bash
export DATABASE_URL="sqlite+aiosqlite:///./dev.db"   # PowerShell: $env:DATABASE_URL="sqlite+aiosqlite:///./dev.db"
```

Then, from `backend/`, install and run:

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Use the same `DATABASE_URL` for `alembic`, the seed, and uvicorn. The SQLite
file (`backend/dev.db`) is upgraded to the latest migration (`0003_contact_topic`).

Run the reminder dispatcher in a second terminal:

```bash
cd backend
python -m app.worker        # polls every REMINDER_POLL_SECONDS (default 30)
```

Alternatively set `RUN_REMINDER_DISPATCHER=true` to run the loop inside the API
process (used by the Playwright suite). If PostgreSQL is not in Docker, point
`DATABASE_URL` in `.env` at any PostgreSQL 16 instance. Email is off by default
per user; enable it in **Notifications → Preferences**. Non-email settings live
in `.env.example` (`SMTP_*`, `REMINDER_*`, `CONTACT_*`).

### Web

```bash
cd frontend
npm install
npm run dev
```

Vite proxies `/api` and `/health` to `http://localhost:8000`.

## Tests and checks

```bash
cd backend
python -m pytest -q          # 77 tests: auth, RBAC, tasks, schedule, audit, insights, contact topics, i18n
ruff check app tests

cd ../frontend
npm run build                # tsc --noEmit + vite build
npm run test:e2e             # 3 Playwright flows; starts API and Vite itself
```

The Playwright flows cover login/tasks/schedule/audit, the reminder inbox, and
an admin CSV export. The suite starts the API and Vite dev server itself when
they are not already running, with `RUN_REMINDER_DISPATCHER=true` and a
one-second poll. It expects the seeded accounts and an empty database. To re-run
it locally against SQLite, recreate `backend/e2e.db` (`alembic upgrade head` then
`python -m app.seed` with `DATABASE_URL=sqlite+aiosqlite:///./e2e.db`) and run
the tests with the backend virtualenv on `PATH`.

## API contract

The OpenAPI document is exported from the FastAPI app and consumed by orval,
which generates typed TanStack Query hooks and MSW mocks.

```bash
cd backend
python -c "import json; from app.main import app; open('../frontend/openapi.json','w',encoding='utf-8').write(json.dumps(app.openapi(), indent=2, ensure_ascii=False))"

cd ../frontend
npm run generate:api         # writes src/lib/generated/
```

Regenerate and commit `openapi.json` plus the generated client whenever a
route or schema changes. CI fails if the generated output drifts. The current
artifacts predate the contact-topic and analytics-timezone additions; refresh
them with the commands above before relying on the generated hooks.

## Repository layout

```
backend/    FastAPI application, worker, migrations, tests, seed, Dockerfile
frontend/   React SPA, i18n resources, generated API client, Dockerfile
docs/       current state, plan, architecture, ER diagram, demo script
openspec/   specs and in-flight changes
```

## Documentation

- [Current state](docs/current-state.md)
- [Project plan](docs/plan_projects.md)
- [Architecture](docs/architecture.md)
- [ER diagram](docs/er-diagram.md)
- [Demo script](docs/demo-script.md)

## OpenSpec

```bash
openspec list                  # changes in flight
openspec status --change task-tracking-core
openspec validate --all
openspec archive task-tracking-core
```

Current changes:

| Change | Scope |
|---|---|
| `task-tracking-core` | foundation, auth, user administration, tasks, scheduling, audit, localization |
| `insights-and-admin` | analytics, notifications, reports, contact support, monitoring |
| `docs-current-state` | current-state, README, plan, ER diagram, architecture, demo docs |

`openspec/specs/` is populated when the implementation changes are archived.

## Team split

| Person | Area |
|---|---|
| P1 | Database and API: schema, migrations, auth, tasks, sessions, admin endpoints |
| P2 | Analytics and backend: statistics, reminders, email, reports, monitoring |
| P3 | Frontend: shell, pages, charts, admin console, i18n |

## License

Course project — not licensed for redistribution.
=======
# todomust
>>>>>>> origin/ahmed
