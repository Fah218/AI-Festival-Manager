"""Focused tests for Step 3: SQLite database configuration, engine, session, and init."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from app.db.config import BACKEND_DIR, DEFAULT_DATABASE_URL, get_database_url
from app.db.init_db import init_db
from app.db.session import create_db_engine, create_session_factory, get_session
from app.models import Base, Event, Festival

EXPECTED_TABLES = {
    "festivals",
    "events",
    "venues",
    "volunteers",
    "volunteer_availabilities",
    "sponsors",
    "budget_categories",
    "financial_transactions",
    "schedule_versions",
    "schedule_entries",
    "volunteer_assignments",
    "crises",
    "change_logs",
}


def test_default_database_url_points_inside_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = get_database_url()
    assert url == DEFAULT_DATABASE_URL
    assert url.startswith("sqlite:///")
    assert (BACKEND_DIR / "festival.db").as_posix() in url


def test_database_url_env_override_uses_temp_db(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    temp_db = tmp_path / "custom_test.db"
    expected_url = f"sqlite:///{temp_db.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", expected_url)

    assert get_database_url() == expected_url

    dev_db = BACKEND_DIR / "festival.db"
    dev_mtime_before = dev_db.stat().st_mtime if dev_db.exists() else None

    test_engine = create_db_engine()
    try:
        init_db(test_engine)
        assert temp_db.exists()
        assert test_engine.url.database == temp_db.as_posix()
        dev_mtime_after = dev_db.stat().st_mtime if dev_db.exists() else None
        assert dev_mtime_after == dev_mtime_before
    finally:
        test_engine.dispose()


def test_engine_creation_and_connection(tmp_path: Path) -> None:
    db_path = tmp_path / "connect_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        with test_engine.connect() as conn:
            result = conn.execute(text("SELECT 1")).scalar_one()
        assert result == 1
    finally:
        test_engine.dispose()


def test_init_db_creates_all_tables_without_seed_data(tmp_path: Path) -> None:
    db_path = tmp_path / "schema_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        init_db(test_engine)
        inspector = inspect(test_engine)
        created_tables = set(inspector.get_table_names())
        assert EXPECTED_TABLES.issubset(created_tables)
        assert created_tables == set(Base.metadata.tables.keys())

        # Verify no seed records were inserted
        with test_engine.connect() as conn:
            for table_name in EXPECTED_TABLES:
                count = conn.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar_one()
                assert count == 0
    finally:
        test_engine.dispose()


def test_init_db_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "idempotent_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        init_db(test_engine)
        init_db(test_engine)
        inspector = inspect(test_engine)
        assert EXPECTED_TABLES.issubset(set(inspector.get_table_names()))
    finally:
        test_engine.dispose()


def test_sqlite_foreign_key_enforcement(tmp_path: Path) -> None:
    db_path = tmp_path / "fk_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        init_db(test_engine)
        with test_engine.connect() as conn:
            fk_status = conn.execute(text("PRAGMA foreign_keys")).scalar_one()
        assert fk_status == 1

        session_factory = create_session_factory(test_engine)
        with get_session(session_factory) as session:
            orphan_event = Event(
                id="E99",
                festival_id="NON_EXISTENT_FEST",
                name="Orphan Event",
                category="Tech",
                speaker="Nobody",
                expected_attendees=50,
                original_budget=Decimal("1000.00"),
                target_volunteers=1,
            )
            session.add(orphan_event)
            with pytest.raises(IntegrityError):
                session.flush()
    finally:
        test_engine.dispose()


def test_session_lifecycle_commit_rollback_and_close(tmp_path: Path) -> None:
    db_path = tmp_path / "session_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    try:
        init_db(test_engine)
        session_factory = create_session_factory(test_engine)

        # Normal commit and close
        with get_session(session_factory) as session:
            fest = Festival(
                id="FEST-TEST",
                name="Test Fest",
                edition="1st",
                start_date=date(2026, 12, 19),
                end_date=date(2026, 12, 21),
                total_attendees=100,
                initial_budget=Decimal("50000.00"),
                currency="INR",
            )
            session.add(fest)
            session.commit()
            assert session.is_active

        # Verify persisted in a fresh session
        with get_session(session_factory) as verify_session:
            loaded = verify_session.get(Festival, "FEST-TEST")
            assert loaded is not None
            assert loaded.name == "Test Fest"

        # Exception triggers rollback and does not hide the error
        with pytest.raises(RuntimeError, match="boom"):
            with get_session(session_factory) as err_session:
                err_session.add(
                    Festival(
                        id="FEST-ROLLBACK",
                        name="Should Rollback",
                        edition="1st",
                        start_date=date(2026, 12, 19),
                        end_date=date(2026, 12, 21),
                        total_attendees=100,
                        initial_budget=Decimal("10000.00"),
                        currency="INR",
                    )
                )
                err_session.flush()
                raise RuntimeError("boom")

        with get_session(session_factory) as check_session:
            assert check_session.get(Festival, "FEST-ROLLBACK") is None
    finally:
        test_engine.dispose()
