"""Database configuration for Festival.AI."""

from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
DEFAULT_SQLITE_PATH = BACKEND_DIR / "festival.db"
DEFAULT_DATABASE_URL = f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}"


def get_database_url() -> str:
    """Return DATABASE_URL from environment, or default to backend/festival.db."""
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url.startswith("postgres://"):
        env_url = "postgresql://" + env_url[len("postgres://") :]
    return env_url if env_url else DEFAULT_DATABASE_URL


DATABASE_URL: str = get_database_url()
