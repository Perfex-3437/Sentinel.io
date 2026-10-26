"""Gumroad webhook ingestion."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Request, status

try:
    from apps.backend.database import ConfigurationError, get_supabase
except ImportError:  # pragma: no cover - supports direct script execution
    from ..database import ConfigurationError, get_supabase

router = APIRouter(tags=["webhooks"])


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _normalize_email(value: Any) -> str | None:
    if value is None:
        return None

    email = str(value).strip()
    return email.lower() if email else None


def _subscription_status(form_data: dict[str, Any]) -> str:
    sale_state = str(form_data.get("sale_state") or form_data.get("status") or "").strip().lower()
    subscription_status = str(
        form_data.get("subscription_status") or form_data.get("subscription_state") or ""
    ).strip().lower()

    if sale_state in {"cancelled", "canceled", "refunded", "failed", "expired", "chargeback"} or subscription_status in {
        "cancelled",
        "canceled",
        "expired",
        "ended",
    }:
        return "cancelled"
    if sale_state in {"trial", "trialing", "on_trial"} or subscription_status in {"trial", "trialing", "on_trial"}:
        return "trial"
    if sale_state in {"paid", "completed", "successful", "active", "fulfilled", "purchased"} or subscription_status in {"active", "paid"}:
        return "active"
    return "active"


@router.post("/webhook/gumroad", status_code=status.HTTP_200_OK)
async def gumroad_webhook(request: Request) -> dict[str, str]:
    content_type = request.headers.get("content-type", "")
    if "application/x-www-form-urlencoded" not in content_type.lower():
        raise HTTPException(status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Unsupported Content-Type")

    form_data = await request.form()
    payload = {key: value for key, value in form_data.items()}
    email = _normalize_email(payload.get("email") or payload.get("buyer_email"))
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Webhook event did not include a customer email")

    product_name = str(payload.get("product_name") or payload.get("product") or payload.get("product_id") or "").strip() or None
    test_ping = _as_bool(payload.get("test"))
    configured_secret = os.getenv("GUMROAD_WEBHOOK_SECRET")

    if not test_ping:
        if not configured_secret:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Gumroad webhook secret is not configured")

        signature = (
            request.headers.get("X-Gumroad-Webhook-Secret")
            or request.headers.get("X-Gumroad-Signature")
            or payload.get("secret")
        )
        if not signature or str(signature) != configured_secret:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Gumroad webhook signature")

    status_value = _subscription_status(payload)
    upsert_payload = {
        "email": email,
        "product_id": product_name,
        "status": status_value,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "gumroad_test_ping": test_ping,
    }

    try:
        existing = get_supabase().table("subscriptions").select("email").eq("email", email).limit(1).execute()
        if existing.data:
            get_supabase().table("subscriptions").update({
                "product_id": product_name,
                "status": status_value,
                "updated_at": upsert_payload["updated_at"],
                "gumroad_test_ping": test_ping,
            }).eq("email", email).execute()
        else:
            get_supabase().table("subscriptions").insert(upsert_payload).execute()
    except ConfigurationError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database configuration unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Unable to persist subscription update") from exc

    return {"status": "processed"}
