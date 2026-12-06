# Demo Script

Target length: 10 minutes. Everything below runs against the seeded local stack.

## Setup before the demo

1. `docker compose up -d --build` — db, mailhog, api, worker, web.
2. The `api` container runs `alembic upgrade head` and `python -m app.seed` on start. For a local (non-Docker) run, execute those commands in `backend/`.
3. Confirm the login page loads at `http://localhost:5173` and Mailhog at `http://localhost:8025`.
4. In the UI, open **Notifications → Preferences** for the demo user and enable **Email reminders** before the reminder step.

Seeded accounts (defaults from `.env.example`):

| Role | Email | Password |
|---|---|---|
| Admin | `admin@todomust.dev` | `admin12345` |
| User | `demo@todomust.dev` | `demo12345` |

## Script

### 1. Login and language (1 min)

- Log in as the demo user.
- Switch the interface to Russian, reload, and show that the choice persisted.
- Point out the user menu and the unread notification badge.

### 2. Create a task (1 min)

- Open **Tasks**, create "Подготовка к семинару" with category `study`,
  estimate 90 minutes, priority high.
- Show it in the list with status `TODO`.

### 3. Schedule a session (2 min)

- Open **Schedule**, click a slot tomorrow evening, attach the task,
  set 18:00–19:30.
- Show the overlap warning by creating a second session over the same time.
- Mention that a reminder row is created automatically 30 minutes before the start.

### 4. Reminder (1 min)

- Create a session starting 31 minutes from now (the demo shortcut) and wait
  for the worker poll (30 seconds by default; `REMINDER_POLL_SECONDS=1` makes it snappier).
- Open **Mailhog** and show the reminder email in the user's profile language.
- Open **Notifications**, show the unread badge, and mark the reminder read;
  the badge disappears after the inbox refreshes.
- If email is disabled, point out that the in-app record is still delivered and
  the row is marked `Email off`.

### 5. Analytics (2 min)

- Open **Analytics** and walk through the three charts:
  completion trend, category split, planned versus actual.
- Change the range with the preset buttons and the date inputs; all charts refetch.
- Switch to English and show the same data with English labels.

### 6. Reports (1 min)

- Open **Reports**, export sessions for the current month.
- Open the CSV and show the localized headers, the BOM, and the guarded cells.
- Show the export under **Export history**; refresh to confirm it persisted.

### 7. Contact (30 s)

- Sign out, open **Contact** from the login page, and submit a message.
- Sign in as the admin; it appears under **Contact inbox** as `New`.

### 8. Admin (2 min)

- Log out, log in as the admin.
- **Users**: block the demo user; show that their login now fails.
- Unblock, change a password, and open the demo user's task list.
- Use **Export tasks** on the demo user and show the download.
- **Audit log**: filter by `user.data_export` and show the export entry, then
  the entries created above.
- **Metrics** and **Health**: show totals, the completion rate, and the database status.
- **Contact inbox**: open the message, move it to `Read`, then `Replied`.

### 9. Close (30 s)

- Summarize: planned versus actual tracking, reminders, analytics,
  localized interface, full admin control under an audit trail.
- Point to the ER diagram and the archived OpenSpec changes.

## Fallbacks

- Email not firing: check that email is enabled in **Notifications → Preferences**
  and that the `worker` service is running (or `RUN_REMINDER_DISPATCHER=true`).
  Show the in-app notification only and explain the worker/SMTP design.
- Reminder not yet visible: the API and inbox poll on an interval, so wait one
  poll cycle or press **Refresh** on the metrics page for the health check.
- Slow analytics: reduce the date range to the last 7 days.
- Any unexpected error: reload, log in again, and continue from the next step;
  the script does not depend on a single long user journey.
