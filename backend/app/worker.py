from __future__ import annotations

import asyncio
import contextlib
import logging

from app.core.config import get_settings
from app.core.db import SessionLocal
from app.services import notifications as notification_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("todomust.worker")


async def run_once() -> int:
    async with SessionLocal() as session:
        try:
            return await notification_service.process_due(session)
        except Exception:  # noqa: BLE001 - the loop must survive a bad batch
            await session.rollback()
            logger.exception("reminder batch failed")
            return 0


async def run_forever() -> None:
    settings = get_settings()
    logger.info(
        "reminder dispatcher started (poll=%ss, lead=%smin)",
        settings.reminder_poll_seconds,
        settings.reminder_lead_minutes,
    )
    try:
        while True:
            processed = await run_once()
            if processed:
                logger.info("processed %s reminder(s)", processed)
            await asyncio.sleep(settings.reminder_poll_seconds)
    except asyncio.CancelledError:
        logger.info("reminder dispatcher stopped")
        raise


def main() -> None:
    with contextlib.suppress(KeyboardInterrupt):
        asyncio.run(run_forever())


if __name__ == "__main__":
    main()
