"""OSINT & Leak Sentinel FastAPI application."""

from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from apps.backend.routers import auth, scans, webhooks
except ImportError:  # pragma: no cover - supports direct script execution
    try:
        from .routers import auth, scans, webhooks
    except ImportError:  # pragma: no cover - legacy local layout
        from routers import auth, scans, webhooks

load_dotenv()

app = FastAPI(
    title="OSINT & Leak Sentinel API",
    version="0.1.0",
    description="Backend MVP for authenticated security scans and subscription management.",
)

origins = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Signature"],
)

app.include_router(auth.router)
app.include_router(scans.router)
app.include_router(webhooks.router)


@app.get("/health", tags=["health"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}
