from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.helpers import auth_header, make_user

TASKS = "/api/v1/tasks"
SCHEDULE = "/api/v1/schedule"


async def create_task(client, headers):
    response = await client.post(
        TASKS, json={"title": "Prepare seminar", "category": "study"}, headers=headers
    )
    return response.json()["id"]


async def add_session(client, headers, task_id, start, end):
    return await client.post(
        f"{TASKS}/{task_id}/sessions",
        json={"start_at": start.isoformat(), "end_at": end.isoformat()},
        headers=headers,
    )


BASE = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)


async def test_create_session(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await create_task(client, headers)

    response = await add_session(
        client, headers, task_id, BASE, BASE + timedelta(minutes=90)
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "PLANNED"
    assert body["task_title"] == "Prepare seminar"
    assert body["overlaps"] == []


async def test_invalid_time_range_rejected(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await create_task(client, headers)

    same_time = await add_session(client, headers, task_id, BASE, BASE)
    reversed_range = await add_session(
        client, headers, task_id, BASE + timedelta(hours=1), BASE
    )

    assert same_time.status_code == 422
    assert reversed_range.status_code == 422


async def test_session_on_foreign_task_is_not_found(client, session_factory):
    owner = await make_user(session_factory)
    other = await make_user(session_factory)
    task_id = await create_task(client, auth_header(owner))

    response = await add_session(
        client,
        auth_header(other),
        task_id,
        BASE,
        BASE + timedelta(hours=1),
    )

    assert response.status_code == 404


async def test_schedule_range_includes_overlaps(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await create_task(client, headers)
    await add_session(
        client, headers, task_id, BASE, BASE + timedelta(hours=1)
    )
    await add_session(
        client,
        headers,
        task_id,
        BASE + timedelta(days=3),
        BASE + timedelta(days=3, hours=1),
    )

    response = await client.get(
        SCHEDULE,
        params={
            "from": (BASE - timedelta(hours=1)).isoformat(),
            "to": (BASE + timedelta(hours=2)).isoformat(),
        },
        headers=headers,
    )

    assert response.status_code == 200
    sessions = response.json()["sessions"]
    assert len(sessions) == 1
    assert sessions[0]["task_id"] == task_id


async def test_overlap_warning_but_save(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await create_task(client, headers)

    first = await add_session(
        client, headers, task_id, BASE, BASE + timedelta(hours=1)
    )
    adjacent = await add_session(
        client,
        headers,
        task_id,
        BASE + timedelta(hours=1),
        BASE + timedelta(hours=2),
    )

    assert first.status_code == 201
    assert adjacent.status_code == 201
    assert adjacent.json()["overlaps"] == []

    second_day = BASE + timedelta(days=1)
    second_first = await add_session(
        client, headers, task_id, second_day, second_day + timedelta(hours=1)
    )
    overlapping = await add_session(
        client,
        headers,
        task_id,
        second_day + timedelta(minutes=30),
        second_day + timedelta(minutes=90),
    )

    assert overlapping.status_code == 201
    assert len(overlapping.json()["overlaps"]) == 1
    assert overlapping.json()["overlaps"][0]["session_id"] == second_first.json()["id"]


async def test_update_and_delete_session(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = await create_task(client, headers)
    created = await add_session(
        client, headers, task_id, BASE, BASE + timedelta(hours=1)
    )
    session_id = created.json()["id"]

    done = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"status": "DONE", "actual_minutes": 45},
        headers=headers,
    )
    assert done.status_code == 200
    assert done.json()["status"] == "DONE"
    assert done.json()["actual_minutes"] == 45

    missed = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"status": "MISSED"},
        headers=headers,
    )
    assert missed.status_code == 200
    assert missed.json()["status"] == "MISSED"

    invalid = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"end_at": (BASE - timedelta(minutes=30)).isoformat()},
        headers=headers,
    )
    assert invalid.status_code == 400

    deleted = await client.delete(f"/api/v1/sessions/{session_id}", headers=headers)
    assert deleted.status_code == 204

    schedule = await client.get(
        SCHEDULE,
        params={"from": BASE.isoformat(), "to": (BASE + timedelta(days=1)).isoformat()},
        headers=headers,
    )
    assert schedule.json()["sessions"] == []


async def test_session_ownership_isolation(client, session_factory):
    owner = await make_user(session_factory)
    other = await make_user(session_factory)
    owner_headers = auth_header(owner)
    task_id = await create_task(client, owner_headers)
    session_id = (
        await add_session(
            client, owner_headers, task_id, BASE, BASE + timedelta(hours=1)
        )
    ).json()["id"]

    update = await client.patch(
        f"/api/v1/sessions/{session_id}",
        json={"status": "DONE"},
        headers=auth_header(other),
    )
    delete = await client.delete(
        f"/api/v1/sessions/{session_id}", headers=auth_header(other)
    )

    assert update.status_code == 404
    assert delete.status_code == 404
