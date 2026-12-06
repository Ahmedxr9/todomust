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
- **worker** — polls due reminders and sends email. Never serves HTTP.
- **web** — single-page application; proxies `/api` to the API in development.
- **db** — PostgreSQL 16 with Alembic migrations.
- **mailhog** — development SMTP sink with a web UI at `:8025`.

## Request flow

1. The SPA sends `Authorization: Bearer <access token>` on every API call.
2. FastAPI resolves the user in `get_current_user`, enforces role rules in `require_admin`, and passes the user to the service layer.
3. Services apply ownership rules and return domain objects; routers map them to Pydantic response schemas.
4. Refresh tokens are httpOnly cookies, rotated on each refresh; logout revokes the stored token.

## Backend layout

```
backend/app/
  main.py            app factory, routers, exception handlers
  core/              settings, security, deps, i18n
  models/            SQLAlchemy models
  schemas/           Pydantic request/response models
  api/v1/<area>/     routers: auth, users, tasks, schedule,
                     notifications, analytics, reports, admin, contact
  services/          business logic: auth, tasks, scheduling,
                     analytics, notifications, reports, audit, metrics
  workers/           dispatcher loop
  templates/email/   Jinja2 reminder templates (en, ru)
```

Routers contain HTTP concerns only. Anything that enforces a rule lives in `services/`, so the audit and ownership rules cannot be bypassed by adding a route.

## Frontend layout

```
frontend/src/
  app/               router, providers, query client
  pages/             route-level screens
  features/          auth, tasks, calendar, analytics,
                     notifications, reports, contact, admin
  components/        shared UI (shadcn/ui based)
  lib/               generated API client, formatting, i18n helpers
  locales/en, ru/    translation namespaces per feature
```

## Data flow decisions

- **Task vs session** — a task is the unit of intent, a session is a concrete time block. Statistics compare planned sessions with recorded actual time.
- **Contract-first** — orval reads the exported OpenAPI document and generates typed TanStack Query hooks and MSW mocks.
- **Audit** — `services/audit.py` is the only writer of `audit_log`; administrative routers must call it.
- **Reminders** — notification rows are the source of truth; the worker claims them with `FOR UPDATE SKIP LOCKED`, so multiple workers cannot double-send.
- **Localization** — frontend strings come from `locales/`; backend errors come from catalogs keyed by message id, resolved from `Accept-Language` with English fallback.

## Environments

| Environment | Database | Email | Frontend |
|---|---|---|---|
| Local | Docker PostgreSQL | Mailhog | Vite dev server |
| CI | PostgreSQL service container | captured/fake | built static bundle |
| Demo | Docker PostgreSQL | Mailhog | built bundle served by nginx or Vite preview |

No production deployment is in scope for this release.
