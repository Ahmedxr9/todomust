# Proposal

## Why

After `task-tracking-core` the system stores plans and outcomes but cannot answer the questions that motivate the project: how much of the plan actually happened, where time goes, and whether reminders keep people on schedule. Administrators also lack the operational view needed to run the service. This change adds the analysis, reminder, export, support, and monitoring layer on top of the core data.

## What Changes

- **Analytics API and dashboard**: summary counters, completion trend, category split, and planned-versus-actual hours, computed from tasks and sessions.
- **Notifications**: reminder jobs derived from planned sessions, an in-app inbox with unread counts, per-user channel preferences, and email delivery through SMTP (Mailhog in development) with localized templates.
- **Reports**: localized CSV export of tasks and sessions for a date range, downloadable from the UI.
- **Admin console**: user table, role and status actions, password reset, per-user task access, and audit-log browsing on the frontend (behavior already specified in `user-administration` and `audit-log`).
- **Contact support**: public contact form plus an administrator inbox with read/replied states.
- **System monitoring**: an administrator metrics summary (accounts, activity, task totals, completion rate) and a health endpoint reporting dependency status.
- **Localized surface for all new text** in English and Russian, including email templates and CSV headers.

## Capabilities

### New Capabilities

- `analytics`: personal statistics derived from tasks and sessions — summary, completion trend, category distribution, and planned-versus-actual time.
- `notifications`: reminder scheduling, the in-app inbox, per-user channel preferences, and email delivery.
- `reporting`: localized CSV export of task and session data for a date range.
- `contact-support`: a public contact form and administrator handling of incoming messages.
- `system-monitoring`: service health reporting and administrator-level usage metrics.

### Modified Capabilities

None — this change adds new behavior. The admin console is a frontend for requirements already specified in `task-tracking-core`.

## Impact

- New backend modules: `api/v1/{analytics,notifications,reports,contact,admin/metrics}`, `services/{analytics,notifications,reports,metrics}`, and an APScheduler worker.
- New database tables: `notifications`, `notification_prefs` (or a JSON column on `users`), `reports`, `contact_messages`.
- New dependencies: APScheduler, aiosmtplib, Jinja2 (email templates); Mailhog already runs in Docker Compose.
- New frontend pages: Analytics, Reports, Notifications, Contact, and the Admin console (users, user detail, audit, inbox, metrics).
- Charts use Recharts; CSV generation is server-side.
- No breaking API changes to `task-tracking-core` endpoints.
