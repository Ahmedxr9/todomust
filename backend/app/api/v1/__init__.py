from fastapi import APIRouter

from app.api.v1 import audit, auth, schedule, tasks, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(tasks.router)
api_router.include_router(tasks.admin_router)
api_router.include_router(schedule.router)
api_router.include_router(audit.router)

__all__ = ["api_router"]
