from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_access_token_round_trip() -> None:
    user_id = uuid.uuid4()

    token, expires_in = create_access_token(user_id, "ADMIN")
    payload = decode_access_token(token)

    assert payload["sub"] == str(user_id)
    assert payload["role"] == "ADMIN"
    assert payload["type"] == "access"
    assert expires_in == get_settings().access_token_minutes * 60


def test_tampered_token_is_rejected() -> None:
    token, _ = create_access_token(uuid.uuid4(), "USER")
    tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")

    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(tampered)


def test_expired_token_is_rejected() -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    expired = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "role": "USER",
            "type": "access",
            "iat": int((now - timedelta(minutes=30)).timestamp()),
            "exp": int((now - timedelta(minutes=20)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )

    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(expired)


def test_refresh_tokens_are_hashed_not_stored_raw() -> None:
    raw, digest = generate_refresh_token()

    assert raw != digest
    assert digest == hash_refresh_token(raw)
    assert len(digest) == 64


def test_password_hash_verification() -> None:
    password_hash = hash_password("correct horse battery staple")

    assert password_hash != "correct horse battery staple"
    assert verify_password("correct horse battery staple", password_hash)
    assert not verify_password("wrong password", password_hash)
