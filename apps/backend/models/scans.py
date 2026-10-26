from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class ScanStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ScanCreateRequest(BaseModel):
    target_domain: str | None = Field(default=None, max_length=253)
    keywords: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("target_domain")
    @classmethod
    def normalize_domain(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
        if not value or "." not in value or " " in value:
            raise ValueError("target_domain must be a valid domain name")
        return value

    @field_validator("keywords")
    @classmethod
    def normalize_keywords(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if any(len(value) > 100 for value in cleaned):
            raise ValueError("keywords must be 100 characters or fewer")
        return cleaned

    def model_post_init(self, __context: Any) -> None:
        if not self.target_domain and not self.keywords:
            raise ValueError("Provide target_domain, keywords, or both")


class Finding(BaseModel):
    source: str
    indicator_type: str
    severity: str
    redacted_match: str
    confidence: float = Field(ge=0, le=1)
    context: str


class ScanLogResponse(BaseModel):
    id: UUID | str
    user_id: UUID | str
    target_domain: str | None = None
    keywords: list[str] = Field(default_factory=list)
    status: ScanStatus
    findings: list[Finding] = Field(default_factory=list)
    ai_evaluation: dict[str, Any] | None = None
    error_message: str | None = None
    created_at: datetime | None = None
    completed_at: datetime | None = None
