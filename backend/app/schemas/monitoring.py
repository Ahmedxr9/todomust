from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class HealthOut(BaseModel):
    status: str
    database: str


class MetricsOut(BaseModel):
    from_date: date
    to_date: date
    total_accounts: int
    admins: int
    users: int
    active_accounts: int
    blocked_accounts: int
    new_registrations: int
    active_users: int
    tasks_created: int
    sessions_planned: int
    sessions_completed: int
    completion_rate: float
