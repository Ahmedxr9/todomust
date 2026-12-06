from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

ReportType = Literal["TASKS", "SESSIONS"]


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    type: ReportType
    target_user_id: uuid.UUID
    from_at: datetime
    to_at: datetime
    locale: str
    created_at: datetime
