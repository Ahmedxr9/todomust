# Proposal

## Why

People plan work in time blocks but never learn whether those plans matched reality: a to-do app records "done", not "planned 90 minutes, actually worked 40". This project delivers that feedback loop — tasks, scheduled sessions, and statistics — and needs an account system plus an administrator role to operate it. This change builds the core tracking loop (accounts, roles, tasks, sessions, localization) that every later capability depends on.

## What Changes

- New **Python 3.13 / FastAPI** backend with PostgreSQL, SQLAlchemy 2 (async), Alembic migrations, and Pydantic v2 schemas.
- New **React 19 / Vite / TypeScript** frontend with i18next localization.
- **Authentication**: register, login, refresh, logout, current-user endpoint; argon2 password hashing; access token + httpOnly refresh cookie.
- **Role-based access control** with `USER` and `ADMIN` roles and a seeded first administrator.
- **User administration**: list/search/filter users, block and unblock, change role, reset password.
- **Task management**: create, read, update, delete tasks with category, priority, status and estimate.
- **Scheduling**: planned sessions (start/end) under a task, week-view queries, overlap warnings.
- **Audit log**: every administrative read or write of another user's data is recorded.
- **Localization**: English and Russian UI, per-user locale, `Accept-Language`-aware API errors.
- **Project foundation**: repository layout, Docker Compose (db, mailhog, api, web), environment configuration, seed script, OpenAPI contract exported for client generation.

## Capabilities

### New Capabilities

- `user-auth`: registration, login, token refresh, logout, and current-session behavior.
- `user-administration`: administrator control over accounts — listing, filtering, blocking, role changes, password resets, and bootstrap of the first admin.
- `task-management`: the task lifecycle, ownership rules, categories, priorities, statuses, and administrator overrides.
- `scheduling`: planned sessions attached to tasks, week-range queries, and overlap detection.
- `audit-log`: recording and reading administrative access to user data.
- `localization`: English/Russian UI strings, per-user language preference, and localized API errors.

### Modified Capabilities

None — this is the first set of specs in the project.

## Impact

- New applications: `backend/` (FastAPI) and `frontend/` (React SPA); new `docker-compose.yml`.
- New PostgreSQL schema and Alembic migration baseline: `users`, `tasks`, `sessions`, `audit_log`.
- New REST API under `/api/v1`, documented by the generated OpenAPI schema at `/docs`.
- Frontend obtains typed hooks and mocks from the OpenAPI contract (orval).
- No external services are required for this change; email delivery arrives in a later change.
- Repository, docs, and OpenSpec context are established here.
