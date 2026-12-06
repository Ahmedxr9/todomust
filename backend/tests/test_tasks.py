from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from tests.helpers import auth_header, make_user

TASKS = "/api/v1/tasks"
ADMIN_TASKS = "/api/v1/admin/tasks"
SCHEDULE = "/api/v1/schedule"


async def create_task(client, headers, **overrides):
    payload = {"title": "Write essay", "category": "study", "priority": "normal"}
    payload.update(overrides)
    return await client.post(TASKS, json=payload, headers=headers)


async def test_create_task(client, session_factory):
    user = await make_user(session_factory)

    response = await create_task(
        client, auth_header(user), description="Draft", estimated_minutes=90
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "TODO"
    assert body["category"] == "study"
    assert body["estimated_minutes"] == 90
    assert body["completed_at"] is None


async def test_invalid_category_and_estimate_rejected(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)

    bad_category = await create_task(client, headers, category="cooking")
    bad_estimate = await create_task(client, headers, estimated_minutes=0)

    assert bad_category.status_code == 422
    assert bad_estimate.status_code == 422


async def test_list_tasks_with_filters(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    created = await create_task(client, headers, title="Study algebra")
    await create_task(client, headers, title="Go running", category="sport")
    task_id = created.json()["id"]
    await client.patch(f"{TASKS}/{task_id}", json={"status": "DONE"}, headers=headers)

    filtered = await client.get(
        TASKS,
        params={"status": "DONE", "category": "study", "q": "algebra"},
        headers=headers,
    )

    assert filtered.status_code == 200
    body = filtered.json()
    assert body["total"] == 1
    assert body["items"][0]["title"] == "Study algebra"


async def test_completion_timestamp_round_trip(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = (await create_task(client, headers)).json()["id"]

    done = await client.patch(
        f"{TASKS}/{task_id}", json={"status": "DONE"}, headers=headers
    )
    assert done.json()["completed_at"] is not None

    reopened = await client.patch(
        f"{TASKS}/{task_id}", json={"status": "IN_PROGRESS"}, headers=headers
    )
    assert reopened.json()["completed_at"] is None


async def test_deleting_task_cascades_sessions(client, session_factory):
    user = await make_user(session_factory)
    headers = auth_header(user)
    task_id = (await create_task(client, headers)).json()["id"]
    start = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)

    session_response = await client.post(
        f"{TASKS}/{task_id}/sessions",
        json={
            "start_at": start.isoformat(),
            "end_at": (start + timedelta(hours=1)).isoformat(),
        },
        headers=headers,
    )
    assert session_response.status_code == 201

    deleted = await client.delete(f"{TASKS}/{task_id}", headers=headers)
    assert deleted.status_code == 204

    schedule = await client.get(
        SCHEDULE,
        params={
            "from": (start - timedelta(days=1)).isoformat(),
            "to": (start + timedelta(days=1)).isoformat(),
        },
        headers=headers,
    )
    assert schedule.json()["sessions"] == []


async def test_ownership_isolation_returns_not_found(client, session_factory):
    owner = await make_user(session_factory)
    intruder = await make_user(session_factory)
    task_id = (await create_task(client, auth_header(owner))).json()["id"]
    intruder_headers = auth_header(intruder)

    read = await client.get(f"{TASKS}/{task_id}", headers=intruder_headers)
    update = await client.patch(
        f"{TASKS}/{task_id}", json={"title": "Hijacked"}, headers=intruder_headers
    )
    delete = await client.delete(f"{TASKS}/{task_id}", headers=intruder_headers)

    assert read.status_code == 404
    assert update.status_code == 404
    assert delete.status_code == 404


async def test_admin_task_override_is_audited(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    owner = await make_user(session_factory)
    task_id = (await create_task(client, auth_header(owner))).json()["id"]
    admin_headers = auth_header(admin)

    read = await client.get(f"{ADMIN_TASKS}/{task_id}", headers=admin_headers)
    update = await client.patch(
        f"{ADMIN_TASKS}/{task_id}",
        json={"title": "Edited by admin"},
        headers=admin_headers,
    )
    delete = await client.delete(f"{ADMIN_TASKS}/{task_id}", headers=admin_headers)

    assert read.status_code == 200
    assert update.status_code == 200
    assert update.json()["title"] == "Edited by admin"
    assert delete.status_code == 204

    audit = await client.get(
        "/api/v1/admin/audit",
        params={"action": "task.admin.update"},
        headers=admin_headers,
    )
    assert audit.json()["total"] == 1
    assert str(audit.json()["items"][0]["entity_id"]) == task_id


async def test_admin_task_override_requires_admin(client, session_factory):
    user = await make_user(session_factory)
    response = await client.get(
        f"{ADMIN_TASKS}/{uuid.uuid4()}", headers=auth_header(user)
    )
    assert response.status_code == 403
