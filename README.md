# TodoMust

Monitoring and analytics for planned tasks: enter what you intend to do,
schedule concrete time blocks, get reminded, and see whether reality matched
the plan. Administrators manage accounts and operate the service.

This is a three-person, two-week MVP built with **OpenSpec**.

## Status

- [x] Project plan and architecture documented
- [x] OpenSpec proposals, specs, designs, and tasks for both changes
- [ ] `task-tracking-core` implemented
- [ ] `insights-and-admin` implemented

## Stack

| Layer | Technology |
|---|---|
| API | Python 3.13, FastAPI, SQLAlchemy 2 (async), Alembic |
| Database | PostgreSQL 16 |
| Frontend | React 19, Vite, TypeScript, TanStack Query, Tailwind, Recharts |
| Auth | JWT access token + rotating httpOnly refresh cookie, argon2 |
| Email | aiosmtplib, Jinja2 templates, Mailhog in development |
| Localization | English and Russian |

## Quick start

> Commands below describe the intended setup; they become runnable as the
> implementation lands.

```bash
cp .env.example .env
docker compose up -d db mailhog
cd backend
uv sync
uv run alembic upgrade head
uv run python -m app.seed
uv run uvicorn app.main:app --reload
```

In a second terminal:

```bash
cd backend && uv run python -m app.workers.reminders
```

In a third:

```bash
cd frontend
npm install
npm run dev
```

- Web: http://localhost:5173
- API docs: http://localhost:8000/docs
- Mailhog: http://localhost:8025

## Repository layout

```
backend/    FastAPI application, worker, migrations, tests
frontend/   React single-page application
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
