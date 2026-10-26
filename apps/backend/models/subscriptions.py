from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class SubscriptionResponse(BaseModel):
    email: str
    product_id: str | None = None
    status: Literal["active", "trial", "cancelled"]
    updated_at: datetime | None = None
