# Design

## Context

Builds on `task-tracking-core` (see that change's specs for tasks, sessions, auth, and audit). All analytics and reminders read the same `tasks` and `sessions` tables; nothing in the core schema is rewritten. Two-week MVP constraints still apply: no caching layer, no message broker, one database.

## Goals / Non-Goals

**Goals:**

- Statistics that are correct with modest data volumes and cheap to maintain (single SQL query per endpoint).
- Reminders that fire once, survive restarts, and never double-send when more than one process runs.
- Exports that open cleanly in Excel with Russian or English headers.
- Email that degrades gracefully: the in-app record is the source of truth.

**Non-Goals:**

- Precomputed/materialized analytics tables, caching, or streaming updates.
- Email bounce handling, unsubscribe links, or deliverability guarantees.
- Recurring reminders, snooze, or reminder lead-time customization (fixed 30 minutes).
- Full-text search over contact messages.

## Decisions

### D1. Reminder rows plus a polling dispatcher

Planning a session writes a row into `notifications` with `status = PENDING`, `channel = IN_APP`, and `scheduled_for = start_at - 30min`. Moving or deleting a session updates or cancels the row. A background loop wakes every 30 seconds, claims due rows with `SELECT ... FOR UPDATE SKIP LOCKED`, sends them, and marks them `SENT` or `EXPIRED`.

This makes duplicate worker instances harmless, survives restarts, and needs no job store. APScheduler is used only to wake the dispatcher on an interval.

*Alternatives:* APScheduler with a persistent job store (job state duplicated with the notification rows, cancellation is fiddly); Celery + Redis (a second infrastructure dependency for one periodic job); sending inline from the API request (blocks the request, lost on crash).

### D2. Analytics computed on demand with SQL aggregates

Each analytics endpoint is one query (or one small set) using `date_trunc`, `FILTER`, and `GROUP BY` against the existing indexes. There are no aggregate tables in this change.

Rationale: at classroom scale (thousands of rows) this is fast and always consistent. A materialized view would add refresh logic and drift for no benefit.

*Alternative:* nightly rollup tables — deferred until data volume justifies it.

### D3. Analytics read the user's configured time zone? No — UTC buckets

Completion trend buckets are computed in UTC and the frontend renders labels in the browser time zone. This avoids a per-user time zone column and keeps SQL simple. The trade-off (a session at 23:30 local can land in the next UTC day) is accepted for the MVP; per-user time zone is listed as future work.

### D4. CSV via stdlib `csv` + streaming response

Exports stream rows with `csv.writer` into a `StreamingResponse` with a UTF-8 BOM so Excel detects the encoding. Headers come from the backend i18n catalog for the requester's locale. Each export writes a `reports` row before streaming.

*Alternatives:* pandas (heavy dependency for a flat export); client-side CSV (loses server-side audit and localization).

### D5. CSV injection guard

Any field beginning with `=`, `+`, `-`, or `@` is prefixed with a single quote before export so spreadsheet software treats it as text. This is a requirement in the spec's spirit even though it is not user-visible.

### D6. Email through aiosmtplib with Jinja2 templates

Templates live at `backend/app/templates/email/{en,ru}/reminder.{html,txt}`. Sending is attempted only when the user enabled email. Success or failure is written to the notification row (`email_status`, `sent_at`); a failure never rolls back the in-app notification.

Mailhog is the development SMTP target; production SMTP is configuration only.

### D7. Contact rate limiting in-process

A token bucket keyed by client IP, held in process memory. With a single API process this is sufficient; the limitation is documented, and Redis-backed limiting is the upgrade path.

*Alternative:* database-based counters — correct across processes but adds a write per submission.

### D8. Metrics are counts only

`/admin/metrics` runs count queries: accounts by role/status, registrations in range, active users (`last_login_at` in range), tasks created in range, and session completion rate. No task text or contact content ever leaves the database through this endpoint.

### D9. Health endpoint

`GET /health` executes `SELECT 1` and returns `{"status": "ok", "database": "up"}` or a 503 with `database: "down"`. It is public by design so Docker and uptime checks can call it; it exposes no version, configuration, or data.

### D10. Frontend structure for the new surface

New feature folders: `features/analytics`, `features/notifications`, `features/reports`, `features/contact`, `features/admin`. Charts use Recharts with tokens from the shadcn theme. Admin console reuses the core user-administration and audit endpoints; it adds no new backend behavior beyond metrics.

## Risks / Trade-offs

- **Reminder latency** → 30-second polling interval; acceptable for sessions planned hours ahead.
- **UTC day boundaries** → documented; per-user time zones later.
- **Email deliverability in the demo** → Mailhog only; in-app is the guaranteed channel.
- **CSV formula injection** → escape leading `= + - @`.
- **Analytics query cost grows with history** → indexes from the core change; add rollups only if a real dataset is slow.
- **In-memory rate limiting resets on restart and is per process** → documented limitation; Redis later.
- **Notification volume** → pagination on the inbox; no retention policy in the MVP.
- **Timezone confusion between API and browser** → API always returns ISO-8601 with offset; formatting only in the frontend.

## Migration Plan

1. New Alembic migration: `notifications`, `reports`, `contact_messages`, and a `notification_prefs` JSON column on `users`.
2. New `worker` service in Docker Compose running the dispatcher loop; the API never starts the loop.
3. Add SMTP settings to `.env.example` (Mailhog defaults) and document them.
4. Deploy API, worker, and frontend together; endpoints are additive, so the core change keeps working if the new UI is not deployed.
5. Rollback: drop the new tables via migration downgrade; core behavior is unaffected.

## Open Questions

- Whether reminder lead time should become per-user (fixed at 30 minutes for now).
- Whether analytics needs a weekly/monthly bucket toggle in the UI (daily only for now).
