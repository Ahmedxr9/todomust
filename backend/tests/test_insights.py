from __future__ import annotations

import csv
import io
from datetime import UTC, date, datetime, timedelta

from app.models.notifications import Notification
from app.services import contact as contact_service
from tests.helpers import auth_header, make_user

TASKS = "/api/v1/tasks"
SCHEDULE = "/api/v1/schedule"


async def make_task(client, headers, title="Study math", category="study"):
    response = await client.post(
        TASKS, json={"title": title, "category": category}, headers=headers
    )
    assert response.status_code == 201
    return response.json()["id"]


async def add_session(client, headers, task_id, start, end):
    response = await client.post(
        f"{TASKS}/{task_id}/sessions",
        json={"start_at": start.isoformat(), "end_at": end.isoformat()},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()["id"]


async def complete_session(client, headers, session_id, minutes):
    response = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"status": "DONE", "actual_minutes": minutes},
        headers=headers,
    )
    assert response.status_code == 200


# ---------------------------------------------------------------- analytics


async def test_summary_zeroed_for_user_without_data(client, session_factory):
    user = await make_user(session_factory)

    response = await client.get("/api/v1/analytics/summary", headers=auth_header(user))

    assert response.status_code == 200
    body = response.json()
    assert body["today"] == {"planned": 0, "completed": 0, "completion_rate": 0.0}
    assert body["week"]["planned"] == 0
    assert body["streak_days"] == 0


async def test_summary_today_and_streak(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)

    first = await add_session(
        client, headers, task_id, now, now + timedelta(hours=1)
    )
    await complete_session(client, headers, first, 50)
    await add_session(
        client, headers, task_id, now + timedelta(hours=2), now + timedelta(hours=3)
    )

    response = await client.get("/api/v1/analytics/summary", headers=headers)

    body = response.json()
    assert body["today"]["planned"] == 2
    assert body["today"]["completed"] == 1
    assert body["today"]["completion_rate"] == 0.5
    assert body["streak_days"] >= 1


async def test_trend_buckets_include_empty_days_and_limit(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime(2026, 3, 1, 9, 0, tzinfo=UTC)
    session_id = await add_session(
        client, headers, task_id, start, start + timedelta(minutes=60)
    )
    await complete_session(client, headers, session_id, 60)

    response = await client.get(
        "/api/v1/analytics/trend",
        params={"from": "2026-03-01", "to": "2026-03-03"},
        headers=headers,
    )

    assert response.status_code == 200
    buckets = response.json()["buckets"]
    assert [bucket["date"] for bucket in buckets] == [
        "2026-03-01",
        "2026-03-02",
        "2026-03-03",
    ]
    assert buckets[0]["planned"] == 1
    assert buckets[0]["completed"] == 1
    assert buckets[1]["planned"] == 0

    too_long = await client.get(
        "/api/v1/analytics/trend",
        params={
            "from": (date(2025, 1, 1)).isoformat(),
            "to": (date(2026, 3, 1)).isoformat(),
        },
        headers=headers,
    )
    assert too_long.status_code == 422


async def test_categories_return_all_four_and_isolate_users(client, session_factory):
    owner = await make_user(session_factory)
    other = await make_user(session_factory)
    headers = auth_header(owner)
    other_headers = auth_header(other)
    start = datetime(2026, 4, 1, 9, 0, tzinfo=UTC)

    for category in ("study", "work"):
        task_id = await make_task(client, headers, title=category, category=category)
        session_id = await add_session(
            client, headers, task_id, start, start + timedelta(minutes=30)
        )
        await complete_session(client, headers, session_id, 30)

    other_task = await make_task(client, other_headers, title="Other", category="sport")
    other_session = await add_session(
        client, other_headers, other_task, start, start + timedelta(minutes=90)
    )
    await complete_session(client, other_headers, other_session, 90)

    response = await client.get(
        "/api/v1/analytics/categories",
        params={"from": "2026-04-01", "to": "2026-04-01"},
        headers=headers,
    )

    body = response.json()
    assert len(body["categories"]) == 4
    totals = {item["category"]: item["minutes"] for item in body["categories"]}
    assert totals == {"study": 30, "work": 30, "sport": 0, "personal": 0}


async def test_planned_vs_actual_and_missing_actual(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime(2026, 5, 1, 9, 0, tzinfo=UTC)

    done = await add_session(
        client, headers, task_id, start, start + timedelta(minutes=60)
    )
    await complete_session(client, headers, done, 45)
    done_without_minutes = await add_session(
        client,
        headers,
        task_id,
        start + timedelta(hours=2),
        start + timedelta(hours=3),
    )
    await client.patch(
        f"/api/v1/sessions/{done_without_minutes}",
        json={"status": "DONE"},
        headers=headers,
    )

    response = await client.get(
        "/api/v1/analytics/time",
        params={"from": "2026-05-01", "to": "2026-05-01"},
        headers=headers,
    )

    body = response.json()
    assert body["planned_minutes"] == 120
    assert body["actual_minutes"] == 45
    assert body["difference"] == -75
    assert body["missing_actual"] == 1


async def test_analytics_requires_authentication(client):
    response = await client.get(
        "/api/v1/analytics/summary", params={"from": "2026-01-01", "to": "2026-01-02"}
    )
    assert response.status_code == 401


# -------------------------------------------------------------- notifications


async def pending_reminders(session_factory):
    from sqlalchemy import select

    async with session_factory() as session:
        return list(
            (
                await session.execute(
                    select(Notification).where(Notification.status == "PENDING")
                )
            ).scalars()
        )


async def test_reminder_is_created_moved_and_cancelled(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime.now(UTC) + timedelta(hours=3)

    session_id = await add_session(
        client, headers, task_id, start, start + timedelta(hours=1)
    )
    reminders = await pending_reminders(session_factory)
    assert len(reminders) == 1
    assert str(reminders[0].session_id) == session_id
    assert reminders[0].scheduled_for.replace(tzinfo=UTC) < start

    moved = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={
            "start_at": (start + timedelta(hours=1)).isoformat(),
            "end_at": (start + timedelta(hours=2)).isoformat(),
        },
        headers=headers,
    )
    assert moved.status_code == 200
    reminders = await pending_reminders(session_factory)
    assert len(reminders) == 1

    await client.delete(f"/api/v1/sessions/{session_id}", headers=headers)
    assert await pending_reminders(session_factory) == []


async def test_session_inside_lead_time_has_no_reminder(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime.now(UTC) + timedelta(minutes=5)

    await add_session(client, headers, task_id, start, start + timedelta(minutes=30))

    assert await pending_reminders(session_factory) == []


async def test_dispatcher_delivers_once_and_inbox_flow(client, session_factory):
    from sqlalchemy import select

    from app.services import notifications as notification_service

    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime.now(UTC) + timedelta(minutes=40)
    await add_session(client, headers, task_id, start, start + timedelta(minutes=30))

    async with session_factory() as session:
        reminder = (
            await session.execute(
                select(Notification).where(Notification.status == "PENDING")
            )
        ).scalar_one()
        due_at = reminder.scheduled_for + timedelta(seconds=1)
        assert await notification_service.process_due(session, now=due_at) == 1

    async with session_factory() as session:
        assert await notification_service.process_due(session, now=due_at) == 0
        reminder = (
            await session.execute(select(Notification))
        ).scalar_one()
        assert reminder.status == "SENT"
        assert reminder.email_status == "SKIPPED"
        assert reminder.read_at is None

    inbox = await client.get("/api/v1/notifications", headers=headers)
    assert inbox.status_code == 200
    body = inbox.json()
    assert body["total"] == 1
    assert body["unread_count"] == 1
    assert body["items"][0]["title"].startswith("Reminder")

    notification_id = body["items"][0]["id"]
    read = await client.patch(
        f"/api/v1/notifications/{notification_id}/read", headers=headers
    )
    assert read.status_code == 200
    assert read.json()["read_at"] is not None
    assert (
        await client.get("/api/v1/notifications", headers=headers)
    ).json()["unread_count"] == 0

    other = await make_user(session_factory)
    forbidden = await client.patch(
        f"/api/v1/notifications/{notification_id}/read",
        headers=auth_header(other),
    )
    assert forbidden.status_code == 404


async def test_mark_all_read(client, session_factory):
    from sqlalchemy import select

    from app.models.base import utcnow

    user = await make_user(session_factory)
    headers = auth_header(user)
    start = datetime.now(UTC) + timedelta(hours=2)
    task_id = await make_task(client, headers)
    for offset in (0, 3):
        moment = start + timedelta(hours=offset)
        await add_session(
            client,
            headers,
            task_id,
            moment,
            moment + timedelta(minutes=30),
        )

    async with session_factory() as session:
        for reminder in (await session.execute(select(Notification))).scalars():
            reminder.status = "SENT"
            reminder.sent_at = utcnow()
        await session.commit()

    response = await client.post("/api/v1/notifications/read-all", headers=headers)
    assert response.status_code == 200
    assert response.json()["updated"] == 2
    assert (
        await client.get("/api/v1/notifications", headers=headers)
    ).json()["unread_count"] == 0


async def test_preferences_defaults_and_email_failure(
    client, session_factory, monkeypatch
):
    from sqlalchemy import select

    from app.services import notifications as notification_service

    user = await make_user(session_factory)
    headers = auth_header(user)

    defaults = await client.get("/api/v1/notifications/preferences", headers=headers)
    assert defaults.json() == {"in_app": True, "email": False}

    updated = await client.patch(
        "/api/v1/notifications/preferences",
        json={"email": True},
        headers=headers,
    )
    assert updated.json() == {"in_app": True, "email": True}

    task_id = await make_task(client, headers)
    start = datetime.now(UTC) + timedelta(minutes=40)
    await add_session(client, headers, task_id, start, start + timedelta(minutes=30))

    async def failing_send(*args, **kwargs):
        raise RuntimeError("smtp down")

    monkeypatch.setattr(notification_service.email_service, "send_reminder", failing_send)

    async with session_factory() as session:
        reminder = (
            await session.execute(
                select(Notification).where(Notification.status == "PENDING")
            )
        ).scalar_one()
        await notification_service.process_due(
            session, now=reminder.scheduled_for + timedelta(seconds=1)
        )

    inbox = await client.get("/api/v1/notifications", headers=headers)
    body = inbox.json()
    assert body["total"] == 1
    async with session_factory() as session:
        reminder = (await session.execute(select(Notification))).scalar_one()
        assert reminder.status == "SENT"
        assert reminder.email_status == "FAILED"
        assert reminder.email_error


async def test_email_templates_render_both_locales():
    from app.services.email import render_reminder

    start = datetime(2026, 7, 1, 12, 0, tzinfo=UTC)
    for locale, expected in (("en", "Reminder"), ("ru", "Напоминание")):
        subject, html, text = render_reminder(locale, "Math", start)
        assert expected.lower() in subject.lower()
        assert "Math" in html and "Math" in text


# -------------------------------------------------------------------- reports


def parse_csv(content: bytes) -> list[list[str]]:
    assert content.startswith(b"\xef\xbb\xbf")
    text = content[3:].decode("utf-8")
    return list(csv.reader(io.StringIO(text)))


async def test_task_export_headers_injection_and_history(client, session_factory):
    user = await make_user(session_factory, locale="ru")
    headers = auth_header(user)
    tricky = '=SUM(1,2), "quoted"\nnext line'
    await make_task(client, headers, title=tricky)

    response = await client.get(
        "/api/v1/reports/tasks",
        params={"from": date.today().isoformat(), "to": date.today().isoformat()},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    rows = parse_csv(response.content)
    assert rows[0][0] == "Название"
    assert rows[1][0].startswith("'=SUM")
    assert "next line" in rows[1][0]

    history = await client.get("/api/v1/reports/history", headers=headers)
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["type"] == "TASKS"


async def test_empty_range_still_exports_header_and_history(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)

    response = await client.get(
        "/api/v1/reports/tasks",
        params={"from": "2020-01-01", "to": "2020-01-31"},
        headers=headers,
    )

    rows = parse_csv(response.content)
    assert len(rows) == 1
    assert rows[0][0] == "Title"
    history = await client.get("/api/v1/reports/history", headers=headers)
    assert history.json()["total"] == 1


async def test_session_export_overlaps_once(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await make_task(client, headers)
    start = datetime(2026, 8, 1, 10, 0, tzinfo=UTC)
    await add_session(
        client, headers, task_id, start, start + timedelta(hours=2)
    )

    response = await client.get(
        "/api/v1/reports/sessions",
        params={"from": "2026-08-01", "to": "2026-08-01"},
        headers=headers,
    )

    rows = parse_csv(response.content)
    assert len(rows) == 2
    assert rows[0][0] == "Task"
    assert rows[1][0] == "Study math"
    assert rows[1][5] == "120"


async def test_admin_export_is_audited_and_users_forbidden(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)
    target_headers = auth_header(target)
    await make_task(client, target_headers, title="Admin export")

    response = await client.get(
        "/api/v1/reports/tasks",
        params={
            "from": date.today().isoformat(),
            "to": date.today().isoformat(),
            "user_id": str(target.id),
        },
        headers=auth_header(admin),
    )
    assert response.status_code == 200

    audit = await client.get(
        "/api/v1/admin/audit",
        params={"action": "user.data_export"},
        headers=auth_header(admin),
    )
    assert audit.json()["total"] == 1

    forbidden = await client.get(
        "/api/v1/reports/tasks",
        params={
            "from": date.today().isoformat(),
            "to": date.today().isoformat(),
            "user_id": str(admin.id),
        },
        headers=target_headers,
    )
    assert forbidden.status_code == 404


# -------------------------------------------------------------------- contact


async def test_contact_submission_and_admin_flow(client, session_factory):
    contact_service.reset_rate_limits()
    payload = {
        "name": "Visitor",
        "email": "visitor@example.com",
        "subject": "Question",
        "body": "How do reminders work?",
    }

    created = await client.post("/api/v1/contact", json=payload)
    assert created.status_code == 201
    assert created.json()["code"] == "contact.received"

    admin = await make_user(session_factory, role="ADMIN")
    headers = auth_header(admin)
    listing = await client.get("/api/v1/admin/contact-messages", headers=headers)
    assert listing.json()["total"] == 1
    message_id = listing.json()["items"][0]["id"]
    assert listing.json()["items"][0]["status"] == "NEW"

    opened = await client.get(
        f"/api/v1/admin/contact-messages/{message_id}", headers=headers
    )
    assert opened.json()["status"] == "READ"

    replied = await client.patch(
        f"/api/v1/admin/contact-messages/{message_id}",
        json={"status": "REPLIED"},
        headers=headers,
    )
    assert replied.json()["status"] == "REPLIED"

    user = await make_user(session_factory)
    forbidden = await client.get(
        "/api/v1/admin/contact-messages", headers=auth_header(user)
    )
    assert forbidden.status_code == 403


async def test_contact_validation_and_rate_limit(client, session_factory):
    contact_service.reset_rate_limits()
    invalid = await client.post(
        "/api/v1/contact",
        json={
            "name": "Visitor",
            "email": "not-an-email",
            "subject": "Hi",
            "body": "short",
        },
    )
    assert invalid.status_code == 422

    payload = {
        "name": "Visitor",
        "email": "visitor@example.com",
        "subject": "Spam",
        "body": "This message is long enough.",
    }
    for _ in range(5):
        assert (await client.post("/api/v1/contact", json=payload)).status_code == 201
    limited = await client.post("/api/v1/contact", json=payload)
    assert limited.status_code == 429
    assert limited.json()["code"] == "error.too_many_requests"


# ----------------------------------------------------------------- monitoring


async def test_metrics_counts_and_no_user_content(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    user = await make_user(session_factory)
    user_headers = auth_header(user)
    task_id = await make_task(client, user_headers, title="Secret task text")
    start = datetime.now(UTC)
    session_id = await add_session(
        client, user_headers, task_id, start, start + timedelta(minutes=60)
    )
    await complete_session(client, user_headers, session_id, 60)

    response = await client.get(
        "/api/v1/admin/metrics",
        params={"from": date.today().isoformat(), "to": date.today().isoformat()},
        headers=auth_header(admin),
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_accounts"] == 2
    assert body["admins"] == 1
    assert body["users"] == 1
    assert body["tasks_created"] == 1
    assert body["sessions_completed"] == 1
    assert "Secret task text" not in response.text

    forbidden = await client.get(
        "/api/v1/admin/metrics",
        params={"from": date.today().isoformat(), "to": date.today().isoformat()},
        headers=user_headers,
    )
    assert forbidden.status_code == 403


async def test_health_reports_database_failure(client):
    from app.core.db import get_db
    from app.main import app

    class BrokenSession:
        async def execute(self, *args, **kwargs):
            raise RuntimeError("database down")

    async def broken_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    response = await client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "down"}
