"""Lemon Squeezy webhook ingestion."""

from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Request, status

from ..database import ConfigurationError, get_supabase
from ..models.webhooks import LemonSqueezyWebhookEvent

router = APIRouter(tags=["webhooks"])
SUPPORTED_EVENTS = {"order_created", "subscription_updated", "subscription_cancelled"}


def _subscription_status(event_name: str, attributes: dict[str, Any]) -> str:
    if event_name == "subscription_cancelled" or attributes.get("status") in {"cancelled", "expired", "past_due", "unpaid"}:
        return "cancelled"
    if attributes.get("status") in {"on_trial", "trialing"}:
        return "trial"
    return "active"


def _extract_email(event: LemonSqueezyWebhookEvent, attributes: dict[str, Any]) -> str | None:
    return attributes.get("user_email") or attributes.get("email") or event.meta.get("custom_data", {}).get("email")


@router.post("/webhook/lemonsqueezy", status_code=status.HTTP_200_OK)
async def lemonsqueezy_webhook(request: Request, x_signature: str | None = Header(default=None, alias="X-Signature")) -> dict[str, str]:
    secret = os.getenv("LEMONSQUEEZY_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="Webhook signing secret is not configured")

    body = await request.body()
    expected_signature = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not x_signature or not hmac.compare_digest(x_signature, expected_signature):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid webhook signature")

    try:
        event = LemonSqueezyWebhookEvent.model_validate_json(body)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook JSON") from exc

    event_name = str(event.meta.get("event_name", ""))
    if event_name not in SUPPORTED_EVENTS:
        return {"status": "ignored"}

    attributes = event.data.get("attributes", {})
    if not isinstance(attributes, dict):
        raise HTTPException(status_code=400, detail="Malformed event attributes")
    email = _extract_email(event, attributes)
    if not email:
        raise HTTPException(status_code=400, detail="Webhook event did not include a customer email")

    product_id = attributes.get("product_id") or event.meta.get("product_id") or attributes.get("variant_id")
    payload = {
        "email": email.lower(),
        "product_id": str(product_id) if product_id is not None else None,
        "status": _subscription_status(event_name, attributes),
        "lemon_squeezy_event": event_name,
        "lemon_squeezy_subscription_id": str(event.data.get("id", "")) or None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        get_supabase().table("subscriptions").upsert(payload, on_conflict="email").execute()
    except ConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database configuration unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail="Unable to persist subscription update") from exc
    return {"status": "processed"}
