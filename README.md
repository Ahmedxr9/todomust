# TodoMust

Monitoring and analytics for planned tasks: enter what you intend to do,
schedule concrete time blocks, get reminded, and see whether reality matched
the plan. Administrators manage accounts and operate the service.

This is a three-person, two-week MVP built with **OpenSpec**.

## Status

- [x] Project plan and architecture documented
- [x] OpenSpec proposals, specs, designs, and tasks for both changes
- [x] `task-tracking-core` implemented (auth, users, tasks, schedule, audit, EN/RU)
- [ ] `insights-and-admin` implemented (analytics, notifications, reports, contact, monitoring)

## Stack

| Layer | Technology |
|---|---|
| API | Python 3.13, FastAPI, SQLAlchemy 2 (async), Alembic |
| Database | PostgreSQL 16 (SQLite in-memory for tests) |
| Frontend | React 19, Vite, TypeScript, TanStack Query, Tailwind CSS |
| Auth | JWT access token + rotating httpOnly refresh cookie, argon2 |
| Localization | English and Russian (i18next + server message catalogs) |
| Email | Mailhog in development; wired in `insights-and-admin` |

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

```bash
docker compose up -d db
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux:        source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload
```

If PostgreSQL is not in Docker, point `DATABASE_URL` in `.env` at any
PostgreSQL 16 instance.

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
python -m pytest -q          # 56 tests: auth, RBAC, tasks, scheduling, audit, i18n
ruff check app tests

cd ../frontend
npm run build                # tsc --noEmit + vite build
npm run test:e2e             # Playwright happy path (needs a seeded, empty database)
```

The Playwright suite starts the API and Vite dev server itself when they are
not already running. It expects the seeded admin account and no sessions in
the current week, which is what CI gets from a fresh service container. To
re-run it locally against the SQLite smoke database, clear `sessions` and
`tasks` first or recreate `backend/e2e.db`.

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
route or schema changes. CI fails if the generated output drifts.

## Repository layout

```
backend/    FastAPI application, migrations, tests, seed, Dockerfile
frontend/   React SPA, i18n resources, generated API client, Dockerfile
docs/       plan, architecture, ER diagram, demo script
openspec/   specs and in-flight changes
```

## Documentation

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

## Team split

| Person | Area |
|---|---|
| P1 | Database and API: schema, migrations, auth, tasks, sessions, admin endpoints |
| P2 | Analytics and backend: statistics, reminders, email, reports, monitoring |
| P3 | Frontend: shell, pages, charts, admin console, i18n |

## License

Course project — not licensed for redistribution.
