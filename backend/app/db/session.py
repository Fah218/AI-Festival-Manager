"""SQLAlchemy 2.0 engine, SQLite PRAGMA configuration, and session lifecycle."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from .config import get_database_url


def create_db_engine(database_url: str | None = None) -> Engine:
    """Create a configured SQLAlchemy engine (enabling SQLite foreign keys)."""
    url = database_url or get_database_url()
    is_sqlite = url.startswith("sqlite")
    connect_args = {"check_same_thread": False} if is_sqlite else {}

    db_engine = create_engine(url, connect_args=connect_args)

    if is_sqlite:
        @event.listens_for(db_engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON;")
            cursor.close()

    return db_engine


def create_session_factory(bind_engine: Engine) -> sessionmaker[Session]:
    """Create a SQLAlchemy 2.0 session factory bound to the given engine."""
    return sessionmaker(
        bind=bind_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )


engine: Engine = create_db_engine()
SessionLocal: sessionmaker[Session] = create_session_factory(engine)


@contextmanager
def get_session(
    session_factory: sessionmaker[Session] | None = None,
) -> Iterator[Session]:
    """Yield a SQLAlchemy Session, rolling back on error and always closing."""
    factory = session_factory or SessionLocal
    session = factory()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
