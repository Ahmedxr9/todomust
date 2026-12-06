from __future__ import annotations

import uuid

from app.core.security import create_access_token, hash_password
from app.models.user import User

DEFAULT_PASSWORD = "password123"


async def make_user(
    session_factory,
    *,
    email: str | None = None,
    role: str = "USER",
    status: str = "ACTIVE",
    locale: str = "en",
    password: str = DEFAULT_PASSWORD,
    display_name: str | None = None,
) -> User:
    email = email or f"user-{uuid.uuid4().hex[:8]}@example.com"
    async with session_factory() as session:
        user = User(
            email=email.lower(),
            password_hash=hash_password(password),
            display_name=display_name or email.split("@")[0],
            role=role,
            status=status,
            locale=locale,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


def auth_header(user: User) -> dict[str, str]:
    token, _ = create_access_token(user.id, user.role)
    return {"Authorization": f"Bearer {token}"}


async def login(client, email: str, password: str = DEFAULT_PASSWORD):
    return await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
