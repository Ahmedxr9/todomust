from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

SupportedLocale = Literal["en", "ru"]
Role = Literal["USER", "ADMIN"]
Status = Literal["ACTIVE", "BLOCKED"]


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(default="", max_length=120)
    locale: SupportedLocale | None = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: EmailStr
    display_name: str
    role: Role
    status: Status
    locale: SupportedLocale
    created_at: datetime
    last_login_at: datetime | None = None


class LocaleUpdate(BaseModel):
    locale: SupportedLocale
