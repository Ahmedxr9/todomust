# Demo Script

Target length: 10 minutes. Everything below runs against the seeded local stack.

## Setup before the demo

1. `docker compose up -d` — db, mailhog, api, worker, web.
2. `alembic upgrade head` and run the seed script.
3. Confirm the login page loads and Mailhog is reachable at `http://localhost:8025`.

Seeded accounts:

| Role | Email | Password |
|---|---|---|
| Admin | `admin@todomust.local` | value from `.env` |
| User | `demo@todomust.local` | value from `.env` |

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

- Open **Schedules**, click a slot tomorrow evening, attach the task,
  set 18:00–19:30.
- Show the overlap warning by creating a second session over the same time.
- Mention that reminders are created automatically.

### 4. Reminder (1 min)

- Open Mailhog and show the reminder email for a session starting soon
  (use the demo shortcut: a session 31 minutes ahead, wait for the worker).
- Open **Notifications** and mark it read; the badge disappears.

### 5. Analytics (2 min)

- Open **Analytics** and walk through the three charts:
  completion trend, category split, planned versus actual.
- Switch to English and show the same data with English labels.

### 6. Reports (1 min)

- Open **Reports**, export sessions for the current month.
- Open the CSV and show the localized headers and correct rows.

### 7. Admin (2 min)

- Log out, log in as the admin.
- **Users**: block the demo user; show that their login now fails.
- Unblock, change a password, and open the demo user's task list.
- **Audit log**: filter by action and show the entries created above.
- **Metrics** and **Health**: show totals and the database status.
- **Contact inbox**: show the message submitted from the public contact form.

### 8. Close (30 s)

- Summarize: planned versus actual tracking, reminders, analytics,
  localized interface, full admin control under an audit trail.
- Point to the ER diagram and the archived OpenSpec changes.

## Fallbacks

- Email not firing: show the in-app notification only and explain the
  worker/SMTP design; Mailhog can be seeded manually if needed.
- Slow analytics: reduce the date range to the last 7 days.
- Any unexpected error: reload, log in again, and continue from the next step;
  the script does not depend on a single long user journey.
