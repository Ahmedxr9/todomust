from __future__ import annotations

from sqlalchemy import func, select

from app.core.config import Settings
from app.models.user import User
from app.seed import seed_admin


def seed_settings(**overrides) -> Settings:
    values = {
        "admin_email": "admin@seed.test",
        "admin_password": "admin12345",
        "admin_name": "Seed Admin",
        "seed_demo_user": False,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


async def test_seed_admin_is_idempotent(session_factory):
    settings = seed_settings()

    async with session_factory() as session:
        first = await seed_admin(session, settings)
        second = await seed_admin(session, settings)

    assert first is not None
    assert second is None

    async with session_factory() as session:
        total = await session.scalar(
            select(func.count(User.id)).where(User.role == "ADMIN")
        )
        admin = await session.scalar(select(User).where(User.role == "ADMIN"))

    assert total == 1
    assert admin.email == "admin@seed.test"
    assert admin.role == "ADMIN"
