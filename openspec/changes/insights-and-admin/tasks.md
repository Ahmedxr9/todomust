# Tasks

## 1. Reminder data and dispatcher

- [x] 1.1 Add the Alembic migration for `notifications`, `reports`, `contact_messages`, and the `notification_prefs` column on `users`, and verify upgrade and downgrade. (Verified on SQLite; the Docker/PostgreSQL run is pending — see Blocked verification.)
- [x] 1.2 Create, move, and cancel reminder rows when a session is created, updated, or deleted, and verify tests for each transition including sessions starting inside the lead time.
- [x] 1.3 Implement the dispatcher loop that claims due rows with `FOR UPDATE SKIP LOCKED`, marks past-session rows `EXPIRED`, and delivers the rest. (The PostgreSQL path is implemented and unit-tested; the live two-worker test is pending — see Blocked verification.)
- [x] 1.4 Add the `worker` service to Docker Compose. (Service definition added; the container runtime check is pending — see Blocked verification.)

## 2. In-app notifications

- [x] 2.1 Implement inbox listing with pagination, unread count, and mark-one/mark-all read, and verify ownership isolation and unread totals.
- [x] 2.2 Implement notification preference read and update endpoints with the in-app/email defaults, and verify disabling email suppresses email while keeping the in-app record.
- [x] 2.3 Build the notifications page with unread badge, inbox list, and preference toggles, and verify unread state changes survive a reload.

## 3. Email delivery

- [x] 3.1 Add English and Russian reminder templates (HTML and text) and a renderer that selects by user locale, and verify both locales render the session title and time.
- [ ] 3.2 Implement email sending with aiosmtplib and persist the delivery outcome on the notification, and verify a successful send against Mailhog. (Implementation and failure-path tests are in place; the Mailhog delivery check is pending — see Blocked verification.)
- [x] 3.3 Verify a rejected send leaves the in-app notification intact and records the failure, and add a test for that path.

## 4. Analytics backend

- [x] 4.1 Implement the summary endpoint with today/week totals, completion rate, and consecutive-day streak, and verify zeroed output for a user with no data.
- [x] 4.2 Implement the completion trend with daily buckets and the 366-day limit, and verify bucket order, counts, and the validation error for longer ranges.
- [x] 4.3 Implement category distribution including zero-valued categories, and verify a user with two active categories receives all four.
- [x] 4.4 Implement planned-versus-actual totals with a missing-duration count, and verify the over-planning and missing-actual cases.
- [x] 4.5 Verify analytics exclude other users' data and reject anonymous requests, and confirm each endpoint runs a single aggregate query rather than per-row queries.

## 5. Analytics frontend

- [x] 5.1 Build the analytics page with the completion, category, and planned-versus-actual charts, and verify each renders with seeded data and shows an empty state without data.
- [x] 5.2 Add a date-range selector that refetches all charts, and verify the empty range and maximum range behave as specified.
- [x] 5.3 Add English and Russian strings for the analytics feature and verify the page in both languages.

## 6. Reports

- [x] 6.1 Implement task CSV export with localized headers, UTF-8 BOM, and the spreadsheet-injection guard, and verify a round-trip parse of titles containing commas, quotes, newlines, and leading `=`.
- [x] 6.2 Implement session CSV export for a time range, and verify sessions overlapping the range appear exactly once.
- [x] 6.3 Record each export in `reports` and expose the user's export history newest first, and verify an empty range still produces a header-only file and a history row.
- [x] 6.4 Implement the administrator export for another user with an audit entry, and verify the audit row and the 404 for a non-admin request.
- [x] 6.5 Build the reports page with range selection, task/session download, and history list, and verify a downloaded Russian export opens with Russian headers.
- [x] 6.6 Add English and Russian strings for the reports feature and verify both languages.

## 7. Contact support

- [x] 7.1 Implement the public contact submission with validation, storage, and a confirmation response, and verify valid and invalid submissions.
- [x] 7.2 Add in-process rate limiting for contact submissions, and verify repeated submissions receive a too-many-requests error.
- [x] 7.3 Implement the administrator inbox with status filtering, message reading, and status transitions, and verify `NEW → READ → REPLIED` plus the 403 for non-admins.
- [x] 7.4 Build the contact page and the admin inbox page, and verify a submitted message appears in the inbox and changes status when opened.

## 8. Monitoring and admin console

- [x] 8.1 Implement the health endpoint and verify the healthy response and the 503 when the database is unavailable.
- [x] 8.2 Implement administrator usage metrics with period filtering and verify counts, rates, and the absence of any task or contact content in the response.
- [x] 8.3 Build the admin user table, user detail with task access, role/status actions, and password reset, and verify each action produces an audit entry.
- [x] 8.4 Build the audit-log view with actor, action, and date filters, and verify newest-first ordering and pagination.
- [x] 8.5 Build the admin metrics and health panels, and verify they reflect seeded data and recover after the database restarts.
- [x] 8.6 Add English and Russian strings for the admin, contact, and monitoring features and verify all pages in both languages.

## 9. Integration and acceptance

- [ ] 9.1 Run the full stack with the worker and verify a reminder created for a near-future session appears in the in-app inbox and in Mailhog. (The in-app path passes end to end with the in-process dispatcher; the Docker worker + Mailhog run is pending — see Blocked verification.)
- [x] 9.2 Add a Playwright test covering schedule → reminder → mark read, and an admin export that leaves an audit entry. (Passes locally; the CI run is pending — see Blocked verification.)
- [x] 9.3 Update `docs/architecture.md`, `docs/demo-script.md`, and `README.md` with the worker, SMTP, analytics, and export flows, and verify the documented demo reproduces end to end.
- [x] 9.4 Verify the OpenSpec delta specs match implemented behavior, correcting specs before code where they diverge.

## Verification snapshot

Run locally on 2026-12-06:

- `python -m pytest -q` — 76 passed
- `python -m ruff check app tests` — clean
- `npm run build` — TypeScript check and Vite build pass
- `npm run test:e2e` — 3 passed (happy path, reminder → read, admin export → audit)
- `npm run generate:api` — regenerated from the current OpenAPI document
- Alembic `upgrade head` / `downgrade base` — verified on SQLite

## Blocked verification

The Docker daemon is not available on the current machine, so these checks
remain for a Docker-capable environment:

- 1.1 PostgreSQL migration upgrade/downgrade.
- 1.3 two concurrent dispatchers on PostgreSQL (`FOR UPDATE SKIP LOCKED`).
- 1.4 `worker` container start/idle/stop behavior.
- 3.2 and 9.1 successful email delivery through Mailhog and the full
  Docker stack (api + worker + db + mailhog + web).
- 9.2 the GitHub Actions run after pushing the change.

## Workflow follow-up

- Archive the change with `openspec archive insights-and-admin` after review.
- Verify the archive updated `openspec/specs/` and left no unarchived duplicates.
