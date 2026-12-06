from fastapi import APIRouter

from app.api.v1 import (
    analytics,
    audit,
    auth,
    contact,
    metrics,
    notifications,
    reports,
    schedule,
    tasks,
    users,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
api_router.include_router(tasks.admin_router)
api_router.include_router(schedule.router)
api_router.include_router(audit.router)
api_router.include_router(analytics.router)
api_router.include_router(notifications.router)
api_router.include_router(reports.router)
api_router.include_router(contact.router)
api_router.include_router(contact.admin_router)
api_router.include_router(metrics.router)

__all__ = ["api_router"]
