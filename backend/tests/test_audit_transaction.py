from __future__ import annotations

from sqlalchemy import func, select

from app.models.audit import AuditLog
from app.models.user import User
from app.services import audit as audit_service
from tests.helpers import make_user


async def test_audit_row_survives_commit(session_factory) -> None:
    actor = await make_user(session_factory, role="ADMIN")

    async with session_factory() as session:
        actor_db = await session.get(User, actor.id)
        assert actor_db is not None
        await audit_service.record(
            session,
            actor=actor_db,
            action="user.block",
            entity="user",
            entity_id=actor.id,
        )
        await session.commit()

    async with session_factory() as session:
        total = await session.scalar(select(func.count(AuditLog.id)))
        assert total == 1


async def test_rolled_back_change_leaves_no_audit_row(session_factory) -> None:
    actor = await make_user(session_factory, role="ADMIN")

    async with session_factory() as session:
        actor_db = await session.get(User, actor.id)
        assert actor_db is not None
        await audit_service.record(
            session,
            actor=actor_db,
            action="user.block",
            entity="user",
            entity_id=actor.id,
        )
        await session.rollback()

    async with session_factory() as session:
        total = await session.scalar(select(func.count(AuditLog.id)))
        assert total == 0
