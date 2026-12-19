"""Idempotent database schema initialization (no seed data insertion)."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine

import app.models  # noqa: F401  Ensure all ORM models are registered on Base.metadata
from app.models import Base

from .session import engine


def init_db(bind_engine: Engine | None = None) -> None:
    """Create all database tables defined on Base.metadata safely (idempotent)."""
    target_engine = bind_engine or engine

    if target_engine.dialect.name == "sqlite":
        db_path = target_engine.url.database
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    Base.metadata.create_all(bind=target_engine)


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at: {engine.url}")
