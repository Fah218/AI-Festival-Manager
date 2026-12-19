"""Database configuration, engine, session, and initialization exports."""

from .config import BACKEND_DIR, DATABASE_URL, DEFAULT_DATABASE_URL, get_database_url
from .session import SessionLocal, create_db_engine, create_session_factory, engine, get_session


def __getattr__(name: str):
    """Lazily expose init_db so `python -m app.db.init_db` avoids runpy warnings."""
    if name == "init_db":
        from .init_db import init_db

        return init_db
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "BACKEND_DIR",
    "DATABASE_URL",
    "DEFAULT_DATABASE_URL",
    "get_database_url",
    "create_db_engine",
    "create_session_factory",
    "engine",
    "SessionLocal",
    "get_session",
    "init_db",
]
