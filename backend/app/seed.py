import asyncio

from sqlalchemy import select

from app.core.config import Settings, get_settings
from app.core.db import SessionLocal
from app.models.user import User
from app.services.auth import create_user


async def seed_admin(session, settings: Settings) -> User | None:
    existing = await session.scalar(select(User).where(User.role == "ADMIN"))
    if existing is not None:
        return None
    admin = await create_user(
        session,
        email=settings.admin_email,
        password=settings.admin_password,
        display_name=settings.admin_name,
        locale=settings.default_locale,
        role="ADMIN",
    )
    await session.commit()
    return admin


async def seed_demo_user(session, settings: Settings) -> User | None:
    if not settings.seed_demo_user:
        return None
    existing = await session.scalar(
        select(User).where(User.email == settings.demo_email.lower())
    )
    if existing is not None:
        return None
    demo = await create_user(
        session,
        email=settings.demo_email,
        password=settings.demo_password,
        display_name=settings.demo_name,
        locale=settings.default_locale,
        role="USER",
    )
    await session.commit()
    return demo


async def main() -> None:
    settings = get_settings()
    async with SessionLocal() as session:
        admin = await seed_admin(session, settings)
        demo = await seed_demo_user(session, settings)
    print(f"admin: {'created' if admin else 'already exists'}")
    print(f"demo user: {'created' if demo else 'already exists or disabled'}")


if __name__ == "__main__":
    asyncio.run(main())
