from __future__ import annotations

from tests.helpers import DEFAULT_PASSWORD, auth_header, make_user

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"
LOGOUT = "/api/v1/auth/logout"
ME = "/api/v1/auth/me"


async def test_register_success(client):
    response = await client.post(
        REGISTER,
        json={
            "email": "Alice@Example.com",
            "password": "password123",
            "display_name": "Alice",
        },
        headers={"Accept-Language": "ru"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert data["role"] == "USER"
    assert data["status"] == "ACTIVE"
    assert data["locale"] == "ru"
    assert "password_hash" not in data


async def test_register_duplicate_email(client):
    payload = {"email": "bob@example.com", "password": "password123"}
    assert (await client.post(REGISTER, json=payload)).status_code == 201

    response = await client.post(
        REGISTER, json={**payload, "email": "BOB@example.com"}
    )

    assert response.status_code == 409
    assert response.json()["code"] == "error.email_taken"


async def test_register_weak_password(client):
    response = await client.post(
        REGISTER, json={"email": "weak@example.com", "password": "short"}
    )
    assert response.status_code == 422


async def test_login_success_sets_refresh_cookie(client, session_factory):
    user = await make_user(session_factory)

    response = await client.post(
        LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert response.cookies.get("refresh_token")


async def test_login_invalid_credentials_are_generic(client, session_factory):
    user = await make_user(session_factory)

    wrong_password = await client.post(
        LOGIN, json={"email": user.email, "password": "wrong-password"}
    )
    unknown_email = await client.post(
        LOGIN, json={"email": "nobody@example.com", "password": DEFAULT_PASSWORD}
    )

    assert wrong_password.status_code == 401
    assert unknown_email.status_code == 401
    assert wrong_password.json()["detail"] == unknown_email.json()["detail"]


async def test_blocked_account_cannot_login(client, session_factory):
    user = await make_user(session_factory, status="BLOCKED")

    response = await client.post(
        LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD}
    )

    assert response.status_code == 403
    assert response.json()["code"] == "error.account_blocked"


async def test_me_returns_profile_without_password(client, session_factory):
    user = await make_user(session_factory, display_name="Alice")

    response = await client.get(ME, headers=auth_header(user))

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == user.email
    assert data["role"] == "USER"
    assert data["status"] == "ACTIVE"
    assert "password_hash" not in data


async def test_anonymous_request_is_rejected(client):
    response = await client.get(ME)
    assert response.status_code == 401


async def test_refresh_rotates_and_revokes_old_token(client, session_factory):
    user = await make_user(session_factory)
    await client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})
    old_refresh = client.cookies.get("refresh_token")
    assert old_refresh

    refreshed = await client.post(REFRESH)
    assert refreshed.status_code == 200
    new_refresh = client.cookies.get("refresh_token")
    assert new_refresh and new_refresh != old_refresh

    client.cookies.set("refresh_token", old_refresh, path="/api/v1/auth")
    reused = await client.post(REFRESH)
    assert reused.status_code == 401
    assert reused.json()["code"] == "error.refresh_invalid"


async def test_logout_revokes_refresh(client, session_factory):
    user = await make_user(session_factory)
    await client.post(LOGIN, json={"email": user.email, "password": DEFAULT_PASSWORD})

    logout = await client.post(LOGOUT)
    assert logout.status_code == 204

    refreshed = await client.post(REFRESH)
    assert refreshed.status_code == 401


async def test_non_admin_cannot_list_users(client, session_factory):
    user = await make_user(session_factory)
    response = await client.get("/api/v1/admin/users", headers=auth_header(user))
    assert response.status_code == 403
    assert response.json()["code"] == "error.forbidden"


async def test_user_can_change_locale(client, session_factory):
    user = await make_user(session_factory, locale="en")
    headers = auth_header(user)

    updated = await client.patch(
        "/api/v1/auth/me/locale", json={"locale": "ru"}, headers=headers
    )

    assert updated.status_code == 200
    assert updated.json()["locale"] == "ru"
    assert (await client.get(ME, headers=headers)).json()["locale"] == "ru"
