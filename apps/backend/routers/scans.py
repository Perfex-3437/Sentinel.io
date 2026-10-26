"""Authenticated manual scan and scan-history APIs."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

try:
    from apps.backend.database import ConfigurationError, get_supabase
    from apps.backend.models.scans import ScanCreateRequest, ScanLogResponse
    from apps.backend.workers.sentinel import run_sentinel_scan
except ImportError:  # pragma: no cover - supports direct script execution
    from ..database import ConfigurationError, get_supabase
    from ..models.scans import ScanCreateRequest, ScanLogResponse
    from ..workers.sentinel import run_sentinel_scan

try:
    from apps.backend.routers.auth import get_current_user
except ImportError:  # pragma: no cover - supports direct script execution
    from .auth import get_current_user

router = APIRouter(prefix="/scans", tags=["scans"])


async def _process_scan(scan_id: str, target_domain: str | None, keywords: list[str]) -> None:
    """Run an MVP scan outside the request response lifecycle."""

    client = get_supabase()
    try:
        client.table("scan_logs").update({"status": "running"}).eq("id", scan_id).execute()
        result = await run_sentinel_scan(target_domain, keywords)
        client.table("scan_logs").update(
            {
                "status": "completed",
                "findings": result["findings"],
                "ai_evaluation": result["ai_evaluation"],
                "completed_at": datetime.now(timezone.utc).isoformat(),
            }
        ).eq("id", scan_id).execute()
    except Exception as exc:
        try:
            client.table("scan_logs").update(
                {
                    "status": "failed",
                    "error_message": str(exc)[:500],
                    "completed_at": datetime.now(timezone.utc).isoformat(),
                }
            ).eq("id", scan_id).execute()
        except Exception:
            return


@router.post("", response_model=ScanLogResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_scan(payload: ScanCreateRequest, current_user: dict[str, Any] = Depends(get_current_user)) -> Any:
    row = {
        "user_id": current_user["id"],
        "target_domain": payload.target_domain,
        "keywords": payload.keywords,
        "status": "queued",
        "findings": [],
    }
    try:
        response = get_supabase().table("scan_logs").insert(row).execute()
        scan = response.data[0]
    except ConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database configuration unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Unable to queue scan") from exc
    asyncio.create_task(_process_scan(str(scan["id"]), payload.target_domain, payload.keywords))
    return scan


@router.get("", response_model=list[ScanLogResponse])
def list_scans(current_user: dict[str, Any] = Depends(get_current_user)) -> list[dict[str, Any]]:
    try:
        response = get_supabase().table("scan_logs").select("*").eq("user_id", current_user["id"]).order("created_at", desc=True).execute()
        return response.data
    except ConfigurationError as exc:
        raise HTTPException(status_code=503, detail="Database configuration unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Unable to retrieve scan logs") from exc
