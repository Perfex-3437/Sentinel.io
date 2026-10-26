"""Supabase client setup and configuration helpers."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from supabase import Client, create_client

for candidate in (
    Path(__file__).resolve().parent / ".env",
    Path(__file__).resolve().parents[2] / ".env",
):
    if candidate.exists():
        load_dotenv(candidate)


class ConfigurationError(RuntimeError):
    """Raised when the API is started without required server configuration."""


def _required_environment(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConfigurationError(f"Missing required environment variable: {name}")
    return value


@lru_cache
def get_supabase() -> Client:
    """Return the server-side Supabase client using the service-role key.

    This client must only be used on the backend. Browser clients should use
    Supabase's publishable/anon key and Row Level Security instead.
    """

    return create_client(
        _required_environment("SUPABASE_URL"),
        _required_environment("SUPABASE_SERVICE_KEY"),
    )
