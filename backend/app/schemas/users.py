from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.auth import Role, Status


class UserUpdate(BaseModel):
    role: Role | None = None
    status: Status | None = None


class PasswordResetRequest(BaseModel):
    password: str = Field(min_length=8, max_length=128)
