from __future__ import annotations

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog
from app.models.user import User


async def record(
    db: AsyncSession,
    *,
    actor: User | None,
    action: str,
    entity: str,
    entity_id: uuid.UUID | None = None,
    outcome: str = "SUCCESS",
    ip: str | None = None,
) -> AuditLog:
    entry = AuditLog(
        actor_id=actor.id if actor is not None else None,
        action=action,
        entity=entity,
        entity_id=entity_id,
        outcome=outcome,
        ip=ip,
    )
    db.add(entry)
    await db.flush()
    return entry
