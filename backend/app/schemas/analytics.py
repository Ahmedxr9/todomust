from __future__ import annotations

from datetime import date

from pydantic import BaseModel

from app.schemas.tasks import Category


class PeriodCounts(BaseModel):
    planned: int
    completed: int
    completion_rate: float


class SummaryOut(BaseModel):
    today: PeriodCounts
    week: PeriodCounts
    streak_days: int


class TrendBucket(BaseModel):
    date: date
    planned: int
    completed: int


class TrendOut(BaseModel):
    buckets: list[TrendBucket]


class CategoryMinutes(BaseModel):
    category: Category
    minutes: int


class CategoryOut(BaseModel):
    categories: list[CategoryMinutes]


class CategoryTime(BaseModel):
    category: Category
    planned_minutes: int
    actual_minutes: int


class TimeOut(BaseModel):
    planned_minutes: int
    actual_minutes: int
    difference: int
    missing_actual: int
    by_category: list[CategoryTime]
