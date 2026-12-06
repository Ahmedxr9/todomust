# Architecture

See `plan_projects.md` for scope and motivation, and the archived OpenSpec changes for the behavioral contracts.

## Components

```
┌─────────────────┐        ┌──────────────────┐        ┌──────────────┐
│  React SPA      │───────▶│  FastAPI         │───────▶│ PostgreSQL 16│
│  Vite + TS      │  /api  │  JWT + RBAC      │        └──────────────┘
│                 │        │  services        │
└─────────────────┘        └────────┬─────────┘
                                    │
                           ┌────────▼─────────┐        ┌──────────────┐
                           │  Worker          │───────▶│ SMTP/Mailhog │
                           │  reminder loop   │        └──────────────┘
                           └──────────────────┘
```

- **api** — REST API, authentication, business rules, OpenAPI document.
- **worker** — polls due reminders and sends email. Never serves HTTP. The same loop can run inside the API process when `RUN_REMINDER_DISPATCHER=true`, which is how the Playwright suite exercises it.
- **web** — single-page application; Vite proxies `/api` to the API in development, nginx does it in the Docker build.
- **db** — PostgreSQL 16 with Alembic migrations.
- **mailhog** — development SMTP sink with a web UI at `:8025`; the worker delivers reminders through it locally and in the demo.

## Request flow

1. The SPA sends `Authorization: Bearer <access token>` on every API call.
2. FastAPI resolves the user in `get_current_user`, enforces role rules in `require_admin`, and passes the user to the service layer.
3. Services apply ownership rules and return domain objects; routers map them to Pydantic response schemas.
4. Access tokens live 15 minutes (`ACCESS_TOKEN_MINUTES`). Refresh tokens are httpOnly cookies scoped to `/api/v1/auth`, rotated on every `/auth/refresh`, and their SHA-256 hash is stored in `refresh_tokens`.
5. Logout revokes the presented refresh token; blocking a user or resetting a password revokes all of that user's refresh tokens. The SPA retries a `401` once through `/auth/refresh` before sending the user back to the login page.

## Backend layout

```
backend/
  app/
    main.py            app factory, routers, exception handlers, /health
    worker.py          reminder dispatcher loop
    seed.py            idempotent admin and demo-user seed
    core/              config, db session, deps, security, i18n catalog
    models/            base, user, task, audit, notifications, report, contact
    schemas/           Pydantic request/response models
    api/v1/            auth users tasks schedule audit analytics notifications
                       reports contact admin
    services/          auth, users, tasks, scheduling, audit, analytics,
                       notifications, email, reports, contact, metrics
    templates/email/   EN/RU reminder HTML and text bodies
  alembic/             env, baseline, and insights migrations
  tests/               pytest + httpx.AsyncClient (SQLite in-memory)
```

Routers contain HTTP concerns only. Anything that enforces a rule lives in `services/`, so the audit and ownership rules cannot be bypassed by adding a route.

## Frontend layout

```
frontend/
  openapi.json         exported backend contract
  orval.config.ts      contract-first client generation
  src/
    main.tsx           providers: QueryClient, Router, Auth, Toasts
    App.tsx            routes and guards
    pages/             dashboard, tasks, schedule, analytics, notifications,
                       reports, contact, login, register, admin console
    features/auth/     session bootstrap, login/logout, locale persistence
    components/        shell, guards, toasts, Tailwind UI primitives
    lib/               api client, formatting, i18n, types, generated/
    locales/en, ru/    one namespace per feature
```

The UI uses Tailwind-based primitives following shadcn/ui conventions. Every
route renders in both languages; the language switch persists to the user
profile via `PATCH /auth/me/locale`.

## Data flow decisions

- **Task vs session** — a task is the unit of intent, a session is a concrete time block. Statistics compare planned sessions with recorded actual time.
- **Contract-first** — orval reads the exported OpenAPI document and generates typed TanStack Query hooks and MSW mocks.
- **Audit** — `services/audit.py` is the only writer of `audit_log`; administrative routers must call it. Mutations write in the same transaction; reads write best-effort.
- **Reminders** — notification rows are the source of truth. Creating, moving, or deleting a session creates, reschedules, or cancels its pending row. The worker claims due rows with `FOR UPDATE SKIP LOCKED` on PostgreSQL, so multiple workers cannot double-send. Email is optional per user; a delivery failure records `email_error` and keeps the in-app row.
- **Analytics** — computed on demand with SQL aggregates over UTC day buckets. The frontend requests the summary, daily trend, category split, and planned-versus-actual totals; ranges are capped at 366 days.
- **Reports** — CSV is generated with the standard library, a UTF-8 BOM for Excel, and a spreadsheet-injection guard. Every export writes a `reports` history row. Administrator exports of another user's data also write an audit entry.
- **Contact** — the public form stores messages and uses a small in-process rate limiter; administrators move messages through `NEW → READ → REPLIED`.
- **Monitoring** — `/health` reports the database status (200 or 503). Administrator metrics are aggregate counts and rates with no task or message content.
- **Localization** — frontend strings come from `locales/`; backend errors and notification/email bodies come from catalogs keyed by message id, resolved from `Accept-Language` or the user's saved locale with English fallback.


## Environments

| Environment | Database                     | Email         | Frontend                                     |
| ----------- | ---------------------------- | ------------- | -------------------------------------------- |
| Local       | Docker PostgreSQL            | Mailhog       | Vite dev server                              |
| CI          | PostgreSQL service container | captured/fake | built static bundle                          |
| Demo        | Docker PostgreSQL            | Mailhog       | built bundle served by nginx or Vite preview |

No production deployment is in scope for this release.
