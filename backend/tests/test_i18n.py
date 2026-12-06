from __future__ import annotations

import uuid

from tests.helpers import auth_header, make_user

REGISTER = "/api/v1/auth/register"


async def test_duplicate_email_error_is_russian(client):
    payload = {"email": "dup@example.com", "password": "password123"}
    await client.post(REGISTER, json=payload)

    response = await client.post(
        REGISTER, json=payload, headers={"Accept-Language": "ru"}
    )

    assert response.status_code == 409
    assert response.json()["code"] == "error.email_taken"
    assert "уже существует" in response.json()["detail"]


async def test_unsupported_locale_falls_back_to_english(client):
    payload = {"email": "dup2@example.com", "password": "password123"}
    await client.post(REGISTER, json=payload)

    response = await client.post(
        REGISTER, json=payload, headers={"Accept-Language": "de-DE"}
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "An account with this email already exists"


async def test_not_found_error_is_russian(client, session_factory):
    user = await make_user(session_factory)

    response = await client.get(
        f"/api/v1/tasks/{uuid.uuid4()}",
        headers={**auth_header(user), "Accept-Language": "ru"},
    )

    assert response.status_code == 404
    assert "не найден" in response.json()["detail"]
