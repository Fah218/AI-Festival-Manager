"""FastAPI dependencies."""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.db.session import SessionLocal, get_session


def get_db() -> Iterator[Session]:
    """Provide a per-request SQLAlchemy Session using the shared Step 3 factory."""
    with get_session(SessionLocal) as session:
        yield session
