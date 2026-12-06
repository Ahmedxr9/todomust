# TodoMust — Project Plan

> Monitoring and analytics service for planned tasks.
> Course project, 3 developers, 2-week MVP.

---

## 1. Summary

TodoMust lets a person plan concrete work blocks ("write essay, Mon 18:00–19:30"),
receive reminders, mark what actually happened, and see statistics on how well the
plan matched reality.

Admins get a control panel: user management, full access to user data under an
audit log, global metrics, support inbox, and system health.

The project is developed with **OpenSpec**: every feature goes through
proposal → spec deltas → tasks → implementation → archive.

---

## 2. Goals and non-goals

### Goals

- A user can register, log in, and manage tasks and scheduled sessions.
- The system reminds the user before a session starts (in-app + email).
- The user sees charts: completion over time, category split, planned vs. actual time.
- The user can export data to CSV.
- An admin can manage accounts and user data, and see the audit trail.
- The UI works in **English and Russian**, switchable per user.
- The project is demo-ready in **2 weeks**.

### Non-goals (v1)

- Recurring sessions and custom recurrence rules.
- PDF reports.
- Telegram / browser push notifications.
- Redis / Celery; teams / workspaces; dark mode.
- Email-based password reset.
- Full production hardening (load tests, HA, observability stack).

---

## 3. Roles and permissions

| Action | User | Admin |
|---|---|---|
| Manage own tasks and sessions | ✅ | ✅ |
| View own analytics and reports | ✅ | ✅ |
| Manage own notification preferences | ✅ | ✅ |
| Submit contact form | ✅ | ✅ |
| List / search users | — | ✅ |
| Block / unblock, change role, reset password | — | ✅ |
| View / edit / delete any user's tasks | — | ✅ (audited) |
| Global metrics, audit log, contact inbox | — | ✅ |

Every admin read or write of another user's data is recorded in `audit_log`
(actor, action, target, timestamp, IP).

---

## 4. Functional requirements by module

### 4.1 Auth
- Register with email + password (argon2 hash).
- Login returns an access token (15 min) and sets a refresh token in an
  httpOnly cookie (7 days).
- Logout revokes the refresh token.
- `GET /auth/me` returns the profile, role and locale.
- First admin is created by a seed script.

### 4.2 Tasks
- CRUD tasks: title, description, category, priority, status, estimate.
- Statuses: `TODO`, `IN_PROGRESS`, `DONE`, `CANCELLED`.
- Fixed category list: study, work, sport, personal.
- Filters: status, category, date range; text search.
- Admin overrides are separate, audited endpoints.

### 4.3 Scheduling
- A session belongs to a task: `start_at`, `end_at`, `actual_minutes`, status.
- Session statuses: `PLANNED`, `DONE`, `MISSED`.
- Week calendar view; click-to-create (no drag-and-drop in v1).
- Overlap check returns a warning (not a hard block).

### 4.4 Notifications
- Reminder jobs created when a session is scheduled (default: 30 min before).
- In-app inbox with unread counter.
- Email delivery through SMTP (Mailhog in dev), localized template.
- Per-user preferences: in-app on/off, email on/off.
- Mark as read / mark all read.

### 4.5 Analytics
- Summary: today, this week, streak, completion rate.
- Completion over time (line chart).
- Tasks by category (pie chart).
- Planned vs. actual hours (bar chart).
- Computed with SQL aggregation; no precomputed tables in v1.

### 4.6 Reports
- CSV export of tasks and sessions for a date range.
- Localized column headers based on user locale.
- Download recorded in `audit_log` for admins only.

### 4.7 Admin console
- User table with search, role and status filters.
- Block/unblock, change role, reset password.
- Open a user's task list; edit/delete their tasks (audited).
- Basic metrics: total users, active users, tasks created, completion rate.
- Audit log with filters by actor, action, date.
- Contact inbox: mark read / replied.

### 4.8 Contact
- Public form: name, email, subject, message.
- Stored in `contact_messages`, visible in the admin inbox.

### 4.9 Internationalization
- `en` and `ru` locale files on the frontend (i18next).
- `locale` stored on the user; browser language as the default.
- API errors respect `Accept-Language`.
- Emails and CSV headers use the user locale.

---

## 5. Architecture

```
┌──────────────┐      ┌──────────────────┐      ┌──────────────┐
│  React SPA   │─────▶│  FastAPI (API)   │─────▶│ PostgreSQL 16│
│  Vite + TS   │      │  JWT + RBAC      │      └──────────────┘
└──────────────┘      │  reminder        │─────▶ SMTP / Mailhog
                      │  dispatcher      │
                      └──────────────────┘
```

- **Backend:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2 (async) + asyncpg,
  Alembic, PyJWT, argon2-cffi, aiosmtplib + Jinja2. APScheduler is only a
  wake-up timer; the polling dispatcher owns delivery.
- **Frontend:** React 19, Vite, TypeScript, TanStack Query, React Router,
  Tailwind + shadcn/ui, Recharts, i18next, react-hook-form + zod.
- **Contract:** FastAPI OpenAPI → **orval** generates typed React Query hooks
  and MSW mocks, so the frontend is never blocked by the backend.
- **Runtime:** Docker Compose — `db`, `mailhog`, `api`, `web`.

### Repository layout

```
backend/
  app/
    main.py
    core/            config, security, deps, i18n
    models/          SQLAlchemy models
    schemas/         Pydantic schemas
    api/v1/          auth, users, tasks, sessions, schedule,
                     notifications, analytics, reports, admin, contact
    services/        analytics, notifications, reports, audit
    workers/         scheduler, jobs
  alembic/
  tests/
frontend/
  src/
    app/             router, providers
    pages/           route-level pages
    features/        auth, tasks, calendar, analytics, admin
    components/      shared UI
    lib/             api client, utils
    locales/en, locales/ru
docker-compose.yml
docs/
  plan_projects.md
  architecture.md
  demo-script.md
openspec/
  config.yaml
  specs/
  changes/
```

---

## 6. Data model

| Table | Key fields |
|---|---|
| `users` | id, email, password_hash, name, role (`USER`/`ADMIN`), status (`ACTIVE`/`BLOCKED`), locale, notification_prefs, created_at, last_login_at |
| `tasks` | id, user_id → users, title, description, category, priority, status, estimated_minutes, created_at, completed_at |
| `sessions` | id, task_id → tasks, start_at, end_at, actual_minutes, status, created_at |
| `notifications` | id, user_id, session_id, channel (`IN_APP`/`EMAIL`), type, body, scheduled_for, sent_at, read_at, status |
| `reports` | id, user_id, type, params, file_path, locale, created_at |
| `audit_log` | id, actor_id, action, entity, entity_id, before/after, ip, created_at |
| `contact_messages` | id, name, email, subject, body, status, assigned_to, created_at |

Indexes: `sessions(user_id, start_at)`, `sessions(task_id)`,
`notifications(user_id, read_at)`, `audit_log(created_at)`, `tasks(user_id, status)`.

The task/session split is the key decision: a task is *what*, a session is *when*.
That is what makes planned-vs-actual analytics meaningful.

---

## 7. API surface

```
auth        POST   /auth/register | /auth/login | /auth/logout | /auth/refresh
            GET    /auth/me
tasks       GET    /tasks          POST /tasks
            GET    /tasks/{id}     PATCH /tasks/{id}   DELETE /tasks/{id}
sessions    GET    /tasks/{id}/sessions      POST /tasks/{id}/sessions
            PATCH  /sessions/{id}            DELETE /sessions/{id}
schedule    GET    /schedule?from&to
analytics   GET    /stats/summary | /stats/completion | /stats/categories
            GET    /stats/time-distribution
notifications GET  /notifications   PATCH /notifications/{id}/read
            POST   /notifications/read-all
            GET    /notifications/preferences
            PATCH  /notifications/preferences
reports     POST   /reports        GET /reports/{id}/download
contact     POST   /contact
admin       GET    /admin/users?search&role&status
            PATCH  /admin/users/{id}
            POST   /admin/users/{id}/reset-password
            GET    /admin/users/{id}/tasks
            PATCH  /admin/tasks/{id}         DELETE /admin/tasks/{id}
            GET    /admin/metrics            GET /admin/audit
            GET    /admin/contact            PATCH /admin/contact/{id}
```

Swagger is served at `/docs`.

---

## 8. Screens

**Shared:** Login · Register · Language switcher (EN/RU)

**User:** Dashboard · Schedules (week calendar) · Tasks · Analytics ·
Reports · Notifications (+ preferences) · Contact · Profile

**Admin:** Overview · Users · User detail (tasks) · Audit log ·
Contact inbox

---

## 9. Schedule (2 weeks)

| Day | P1 — DB & API | P2 — Analytics/backend | P3 — Frontend |
|---|---|---|---|
| 1 | All hands: OpenSpec proposals, scaffold, Docker, schema, OpenAPI → orval, i18n, seed admin | | |
| 2 | Auth API (JWT, argon2, RBAC) | Analytics SQL skeleton + fixtures | App shell, routing, i18n, login |
| 3 | Users + admin user endpoints | Notification model + scheduler spike | Auth flow, protected routes |
| 4 | Tasks CRUD | Scheduler → in-app notification | Tasks list + form |
| 5 | Sessions API + overlap check | Analytics endpoints | Tasks filters, week calendar |
| 6 | Admin task overrides, contact API | Unread counts, prefs | Calendar interactions, task detail |
| 7 | **Checkpoint demo** — no new features, fix blockers | | |
| 8 | Auth/session tests | Email reminders (Mailhog) | Notifications inbox + prefs |
| 9 | Reports CSV endpoint | Admin metrics | Analytics page (Recharts) |
| 10 | Contact + audit hook | Report generation, audit writes | Reports page |
| 11 | Admin endpoints final | Seed data + backend tests | Admin pages |
| 12 | **Integration day** — end-to-end wiring, fix contract drift | | |
| 13 | E2E smoke, empty states, validation, docs, ER diagram | | |
| 14 | Buffer: demo script, archive OpenSpec changes, submit | | |

### Team split

- **P1 — Database & API:** schema, Alembic migrations, auth, RBAC, tasks,
  sessions, admin endpoints, contact.
- **P2 — Analytics & backend:** analytics queries, scheduler, notifications,
  email, reports, audit log, seed data, backend tests.
- **P3 — Frontend:** app shell, i18n, all pages, charts, admin UI.

### Checkpoint rule

Day 7 is the real deadline. If auth + tasks + calendar are not working, cut
email, CSV export and the third chart immediately.

---

## 10. OpenSpec workflow

Two changes, each written on Day 1, applied and archived in the same sprint.

| Change | Capabilities | Days |
|---|---|---|
| `task-tracking-core` | foundation, auth, user-management, tasks, scheduling, i18n | 1–7 |
| `insights-and-admin` | analytics, notifications, reporting, contact-support, audit-log | 8–12 |

Workflow per change:

1. `openspec propose` → proposal, design, delta specs, tasks.
2. Team review; lock scope.
3. Implement tasks in order.
4. Run tests; update spec deltas if reality diverges.
5. `openspec archive`.

`openspec/config.yaml` `context` is updated on Day 1 with the constraints that
cannot be inferred from code: EN/RU, 2-week MVP, audit every admin access.

---

## 11. Definition of Done

- `docker compose up` starts db, mailhog, api, web.
- A seeded admin and a seeded demo user can log in.
- A user can create a task and a session, see it in the calendar, and receive
  an in-app reminder.
- Analytics shows three charts with real seeded data.
- CSV export downloads and opens correctly in Excel.
- An admin can block a user, change a role, view and delete a user's task, and
  see the action in the audit log.
- The contact form submission appears in the admin inbox.
- Language switches EN ⇄ RU across the UI.
- `README.md` explains setup, the ER diagram is included, Swagger is reachable.
- Both OpenSpec changes are archived.

---

## 12. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Two weeks is demo-grade, not production | Locked scope, pre-agreed cut list, Day 7 checkpoint |
| Frontend blocked by missing API | OpenAPI → orval on Day 1; MSW mocks |
| Contract drift | Regenerate the client every evening; integration day |
| Calendar UI takes longer than planned | Simple week grid, click-to-create, no drag-and-drop |
| Email deliverability | Mailhog for the demo; in-app is the guaranteed channel |
| Reminder double-send | Polling dispatcher with `FOR UPDATE SKIP LOCKED`; APScheduler only wakes it |
| Admin access to user data looks unsafe | Immutable audit log; admin banner when viewing user data |
| Russian translations lag behind | One locale file per feature; no translation of demo junk |

---

## 13. Deliverables

**Code:** backend, frontend, Docker Compose, seed script, tests.

**Docs (`docs/`):**

- `plan_projects.md` — this document.
- `architecture.md` — components, request flow, decisions.
- `er-diagram` — image or Mermaid source.
- `demo-script.md` — step-by-step defense walkthrough.

**OpenSpec:** `openspec/specs/` (main specs) and archived changes.

**Presentation:** 10-minute demo — login, create task, schedule, reminder,
analytics, admin block + audit, language switch.

---

## 14. After the MVP (next semester)

- Recurring sessions with RRULE.
- PDF reports and scheduled email digests.
- Telegram bot and browser push.
- Team/workspace collaboration.
- Precomputed analytics tables and caching.
- Deployment to a cloud host with CI/CD.
