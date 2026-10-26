from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LemonSqueezyWebhookEvent(BaseModel):
    """Permissive envelope for Lemon Squeezy webhook payloads.

    Lemon Squeezy event data is versioned externally, so attributes remain a
    dictionary and are normalized by the webhook handler.
    """

    model_config = ConfigDict(extra="allow")

    meta: dict[str, Any] = Field(default_factory=dict)
    data: dict[str, Any]
