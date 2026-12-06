from __future__ import annotations

import uuid

from tests.helpers import DEFAULT_PASSWORD, auth_header, make_user

USERS = "/api/v1/admin/users"
AUDIT = "/api/v1/admin/audit"


async def test_list_users_with_filters_and_pagination(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    await make_user(session_factory, email="blocked@example.com", status="BLOCKED")
    await make_user(session_factory, email="active@example.com")

    response = await client.get(
        USERS, params={"status": "BLOCKED"}, headers=auth_header(admin)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["page"] == 1
    assert [item["email"] for item in body["items"]] == ["blocked@example.com"]


async def test_search_users_by_email_fragment(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    await make_user(session_factory, email="findme@example.com")
    await make_user(session_factory, email="other@example.com")

    response = await client.get(
        USERS, params={"search": "FINDME"}, headers=auth_header(admin)
    )

    assert response.json()["total"] == 1
    assert response.json()["items"][0]["email"] == "findme@example.com"


async def test_block_and_unblock_user(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory, email="target@example.com")
    headers = auth_header(admin)

    blocked = await client.patch(
        f"{USERS}/{target.id}", json={"status": "BLOCKED"}, headers=headers
    )
    assert blocked.status_code == 200
    assert blocked.json()["status"] == "BLOCKED"

    login_blocked = await client.post(
        "/api/v1/auth/login",
        json={"email": target.email, "password": DEFAULT_PASSWORD},
    )
    assert login_blocked.status_code == 403

    unblocked = await client.patch(
        f"{USERS}/{target.id}", json={"status": "ACTIVE"}, headers=headers
    )
    assert unblocked.status_code == 200
    login_ok = await client.post(
        "/api/v1/auth/login",
        json={"email": target.email, "password": DEFAULT_PASSWORD},
    )
    assert login_ok.status_code == 200


async def test_admin_cannot_block_self(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")

    response = await client.patch(
        f"{USERS}/{admin.id}",
        json={"status": "BLOCKED"},
        headers=auth_header(admin),
    )

    assert response.status_code == 400
    assert response.json()["code"] == "error.cannot_block_self"


async def test_cannot_demote_last_admin(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")

    response = await client.patch(
        f"{USERS}/{admin.id}", json={"role": "USER"}, headers=auth_header(admin)
    )

    assert response.status_code == 400
    assert response.json()["code"] == "error.last_admin"


async def test_promote_user_to_admin(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)

    response = await client.patch(
        f"{USERS}/{target.id}", json={"role": "ADMIN"}, headers=auth_header(admin)
    )

    assert response.status_code == 200
    assert response.json()["role"] == "ADMIN"


async def test_password_reset_revokes_tokens_and_changes_login(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)
    await client.post(
        "/api/v1/auth/login",
        json={"email": target.email, "password": DEFAULT_PASSWORD},
    )
    assert client.cookies.get("refresh_token")

    reset = await client.post(
        f"{USERS}/{target.id}/reset-password",
        json={"password": "newpassword123"},
        headers=auth_header(admin),
    )
    assert reset.status_code == 204

    refresh_with_old_token = await client.post("/api/v1/auth/refresh")
    assert refresh_with_old_token.status_code == 401

    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": target.email, "password": DEFAULT_PASSWORD},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": target.email, "password": "newpassword123"},
    )
    assert new_login.status_code == 200


async def test_admin_actions_are_audited(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)
    headers = auth_header(admin)

    await client.patch(
        f"{USERS}/{target.id}", json={"status": "BLOCKED"}, headers=headers
    )
    await client.patch(f"{USERS}/{target.id}", json={"role": "ADMIN"}, headers=headers)
    await client.post(
        f"{USERS}/{target.id}/reset-password",
        json={"password": "anotherpass123"},
        headers=headers,
    )

    audit = await client.get(AUDIT, headers=headers)
    assert audit.status_code == 200
    actions = [item["action"] for item in audit.json()["items"]]
    assert "user.block" in actions
    assert "user.role" in actions
    assert "user.password_reset" in actions


async def test_audit_log_filters_and_forbids_users(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)
    viewer = await make_user(session_factory)
    await client.patch(
        f"{USERS}/{target.id}",
        json={"status": "BLOCKED"},
        headers=auth_header(admin),
    )

    filtered = await client.get(
        AUDIT, params={"action": "user.block"}, headers=auth_header(admin)
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert str(filtered.json()["items"][0]["actor_id"]) == str(admin.id)

    forbidden = await client.get(AUDIT, headers=auth_header(viewer))
    assert forbidden.status_code == 403


async def test_admin_reads_user_tasks_and_is_audited(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    target = await make_user(session_factory)
    target_headers = auth_header(target)

    created = await client.post(
        "/api/v1/tasks",
        json={"title": "Admin visible task", "category": "work"},
        headers=target_headers,
    )
    assert created.status_code == 201

    response = await client.get(
        f"{USERS}/{target.id}/tasks", headers=auth_header(admin)
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1

    audit = await client.get(
        AUDIT, params={"action": "user.tasks.read"}, headers=auth_header(admin)
    )
    assert audit.json()["total"] == 1


async def test_unknown_user_returns_not_found(client, session_factory):
    admin = await make_user(session_factory, role="ADMIN")
    response = await client.patch(
        f"{USERS}/{uuid.uuid4()}",
        json={"role": "ADMIN"},
        headers=auth_header(admin),
    )
    assert response.status_code == 404
