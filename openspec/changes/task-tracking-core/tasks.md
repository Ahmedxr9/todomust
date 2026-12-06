# Tasks

## 1. Foundation and tooling

- [x] 1.1 Create the backend package layout (`backend/app/{core,models,schemas,api/v1,services}`) with a minimal FastAPI app and `GET /health`, and verify a `python -m venv` environment with `pip install -r requirements-dev.txt` plus `python -m pytest` starts cleanly.
- [x] 1.2 Scaffold the frontend (`frontend/`) with Vite + React + TypeScript, router, Tailwind and shadcn/ui, and verify `npm run build` succeeds.
- [x] 1.3 Add `docker-compose.yml` (db, mailhog, api, web), `.env.example`, and a Makefile/README target, and verify `docker compose config` is valid and the database health check passes.
- [x] 1.4 Implement typed settings (`pydantic-settings`) for database URL, JWT secret, token lifetimes, admin seed credentials, and CORS, and verify a unit test loads values from environment variables.
- [x] 1.5 Add `README.md` and `docs/` stubs, and verify every documented command runs as written on a clean checkout.

## 2. Data model and migrations

- [x] 2.1 Add the SQLAlchemy base, `User` and `RefreshToken` models, and verify an Alembic autogenerate detects the expected tables and columns.
- [x] 2.2 Add `Task` and `Session` models with foreign keys, enum constraints, and indexes on `(user_id, status)` and `(user_id, start_at)`, and verify constraint tests reject invalid category, priority, and status values.
- [x] 2.3 Add the append-only `AuditLog` model with actor, action, entity, entity_id, outcome, IP, and timestamp, and verify no update/delete helpers exist.
- [x] 2.4 Write the baseline Alembic migration and verify `alembic upgrade head` then `alembic downgrade base` against a fresh database.
- [x] 2.5 Implement the idempotent admin seed script and verify two consecutive runs leave exactly one administrator.

## 3. Authentication and RBAC

- [x] 3.1 Implement argon2 hashing plus access/refresh token creation and verification, and verify unit tests for valid, expired, and tampered tokens.
- [x] 3.2 Implement `POST /auth/register` with email normalization, password policy, and default locale from `Accept-Language`, and verify tests for success, duplicate email, and weak password.
- [x] 3.3 Implement `POST /auth/login`, refresh-token rotation, and `POST /auth/logout`, and verify tests for valid login, generic invalid-credential errors, blocked accounts, and revoked refresh tokens.
- [x] 3.4 Implement `get_current_user` and `require_admin` dependencies, and verify anonymous requests receive 401 and non-admin requests receive 403.
- [x] 3.5 Implement `GET /auth/me`, and verify the response contains role, status, and locale and never the password hash.
- [x] 3.6 Document the auth flow in `docs/architecture.md`, and verify the flow description matches the implemented cookies and headers.

## 4. User administration and audit

- [x] 4.1 Implement paginated user listing with role, status, and text filters, and verify tests for filtering and pagination metadata.
- [x] 4.2 Implement block and unblock with refresh-token revocation and the last-active-admin guard, and verify tests for blocking, unblocking, and self/last-admin rejection.
- [x] 4.3 Implement role change with the last-active-admin guard, and verify tests for promotion and rejected demotion of the last admin.
- [x] 4.4 Implement administrator password reset with token revocation and no plaintext persistence, and verify the old password stops working.
- [x] 4.5 Implement the audit `record()` helper and call it from every user-administration mutation in the same transaction, and verify a rolled-back change leaves no audit row and a committed one leaves exactly one.
- [x] 4.6 Implement the audit-log read endpoint with actor, action, and date filters, and verify newest-first ordering, pagination, and a 403 for non-admins.

## 5. Task management

- [x] 5.1 Implement task creation and listing with category, priority, status, estimate, text, and date filters, and verify validation, pagination, and owner-only visibility.
- [x] 5.2 Implement task update and delete with completion-timestamp handling and session cascade, and verify tests for completing, reopening, and deleting a task with sessions.
- [x] 5.3 Enforce ownership isolation with not-found responses, and verify cross-user read, update, and delete attempts all return 404.
- [x] 5.4 Implement administrator task read, update, and delete endpoints that write audit entries, and verify the audit row names the administrator and the task.

## 6. Scheduling

- [x] 6.1 Implement session creation with start/end validation and task ownership checks, and verify invalid ranges and foreign tasks are rejected.
- [x] 6.2 Implement the week-range schedule query with task titles and categories via `selectinload`, and verify overlapping sessions are included and out-of-range ones excluded.
- [x] 6.3 Implement overlap detection that warns without blocking and ignores exactly adjacent sessions, and verify both cases.
- [x] 6.4 Implement session update and delete with status and actual-duration handling, and verify marking done, marking missed, and deletion.

## 7. Localization

- [x] 7.1 Add English and Russian backend message catalogs and an exception handler that resolves `Accept-Language` with English fallback, and verify Russian and unsupported-locale error responses.
- [x] 7.2 Configure i18next with one namespace per feature, a language switcher, and persistence to the user profile, and verify switching EN ⇄ RU keeps the session alive.
- [ ] 7.3 Add locale-aware date, time, and number formatting, and verify Russian formatting in a component test.

## 8. Frontend application

- [x] 8.1 Configure orval against the exported OpenAPI document with generated TanStack Query hooks and MSW mocks, and verify the generated client type-checks.
- [x] 8.2 Build login, registration, and protected routing with silent token refresh, and verify logout and expired-session behavior.
- [x] 8.3 Build the application shell (navigation, user menu, language switcher) and verify every route renders in both languages.
- [x] 8.4 Build the task list, filters, create/edit form, and delete flow, and verify against the running API.
- [x] 8.5 Build the week calendar with click-to-create sessions and visible overlap warnings, and verify sessions appear at the correct times.
- [x] 8.6 Build the admin user table, role/status actions, password reset, and audit-log view, and verify each action appears in the audit log.

## 9. Integration and acceptance

- [ ] 9.1 Run the full stack with `docker compose up`, log in as the seeded admin, create a task and session, and verify the week view shows it.
- [x] 9.2 Add a CI check that regenerates the orval client and fails on an uncommitted diff, and verify it fails when a schema field is renamed.
- [x] 9.3 Add a Playwright happy-path test (login → create task → schedule session → admin audit), and verify it passes in CI.
- [x] 9.4 Update `docs/architecture.md`, `docs/er-diagram.md`, and `README.md` with the final schema and commands, and verify the documented setup reproduces the demo.

## Workflow follow-up

- Archive the change with `openspec archive task-tracking-core` after review.
- Verify the archive updated `openspec/specs/` and left no unarchived duplicates.
