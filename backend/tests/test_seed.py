"""Focused tests for Step 4: data enrichment and deterministic database seeding."""

from __future__ import annotations

import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.db.init_db import init_db
from app.db.seed import DEFAULT_SEED_DIR, FESTIVAL_ID, SeedValidationError, seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.models import (
    BudgetCategory,
    ChangeLog,
    Event,
    Festival,
    FinancialTransaction,
    ScheduleEntry,
    ScheduleVersion,
    Sponsor,
    Venue,
    Volunteer,
    VolunteerAssignment,
    VolunteerAvailability,
)


@pytest.fixture()
def temp_db_session_factory(tmp_path: Path):
    db_path = tmp_path / "seed_test.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    factory = create_session_factory(test_engine)
    try:
        yield factory
    finally:
        test_engine.dispose()


def test_seed_succeeds_and_inserts_expected_counts(temp_db_session_factory) -> None:
    with get_session(temp_db_session_factory) as session:
        result = seed_database(session)
        assert result.status == "seeded"

        assert session.scalar(select(func.count(Festival.id))) == 1
        assert session.scalar(select(func.count(Venue.id))) == 10
        assert session.scalar(select(func.count(Event.id))) == 30
        assert session.scalar(select(func.count(Volunteer.id))) == 50
        assert session.scalar(select(func.count(VolunteerAvailability.id))) == 150
        assert session.scalar(select(func.count(Sponsor.id))) == 3
        assert session.scalar(select(func.count(BudgetCategory.id))) == 6
        assert session.scalar(select(func.count(ScheduleVersion.id))) == 1
        assert session.scalar(select(func.count(ScheduleEntry.id))) == 30
        assert session.scalar(select(func.count(VolunteerAssignment.id))) == 50
        assert session.scalar(select(func.count(FinancialTransaction.id))) == 39
        assert session.scalar(select(func.count(ChangeLog.id))) == 3


def test_enrichment_and_financial_separation(temp_db_session_factory) -> None:
    with get_session(temp_db_session_factory) as session:
        seed_database(session)

        e01 = session.get(Event, "E01")
        assert e01 is not None
        assert e01.duration_minutes == 90
        assert e01.priority == 1
        assert e01.min_volunteers is not None and e01.min_volunteers <= e01.target_volunteers
        assert isinstance(e01.required_facilities, list)

        # Demo workshop scenario must NOT be in the main 30-event dataset
        assert session.get(Event, "DEMO-E01") is None

        # Financial separation: actual category spend = 359,000; planned events = 752,500; sponsors = 275,000
        actual_spend = session.scalar(
            select(func.sum(FinancialTransaction.amount)).where(
                FinancialTransaction.transaction_type == "Expense",
                FinancialTransaction.transaction_status == "Actual",
            )
        )
        planned_events = session.scalar(
            select(func.sum(FinancialTransaction.amount)).where(
                FinancialTransaction.transaction_type == "Expense",
                FinancialTransaction.transaction_status == "Planned",
            )
        )
        sponsor_total = session.scalar(
            select(func.sum(FinancialTransaction.amount)).where(
                FinancialTransaction.transaction_type == "SponsorFunding",
            )
        )
        assert actual_spend == Decimal("359000.00")
        assert planned_events == Decimal("752500.00")
        assert sponsor_total == Decimal("275000.00")


def test_completed_events_have_no_active_volunteer_assignments(temp_db_session_factory) -> None:
    with get_session(temp_db_session_factory) as session:
        seed_database(session)

        active_on_completed = session.scalar(
            select(func.count(VolunteerAssignment.id))
            .join(ScheduleEntry, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
            .where(
                ScheduleEntry.status == "Completed",
                VolunteerAssignment.assignment_status == "Assigned",
            )
        )
        assert active_on_completed == 0


def test_repeated_seeding_skips_and_preserves_existing_records(temp_db_session_factory) -> None:
    with get_session(temp_db_session_factory) as session:
        first = seed_database(session)
        assert first.status == "seeded"

        # Simulate operational modification
        fest = session.get(Festival, FESTIVAL_ID)
        assert fest is not None
        fest.name = "MODIFIED BY OPERATOR"
        session.commit()

        second = seed_database(session)
        assert second.status == "skipped"

        assert session.scalar(select(func.count(Event.id))) == 30
        assert session.get(Festival, FESTIVAL_ID).name == "MODIFIED BY OPERATOR"


def test_invalid_json_and_missing_fields_raise_validation_error(
    temp_db_session_factory, tmp_path: Path
) -> None:
    bad_dir = tmp_path / "bad_seed"
    shutil.copytree(DEFAULT_SEED_DIR, bad_dir)
    (bad_dir / "events.json").write_text("{not valid json", encoding="utf-8")

    with get_session(temp_db_session_factory) as session:
        with pytest.raises(SeedValidationError, match="Invalid JSON"):
            seed_database(session, seed_dir=bad_dir)

    # Missing required field
    (bad_dir / "events.json").write_text('[{"id": "E01"}]', encoding="utf-8")
    with get_session(temp_db_session_factory) as session:
        with pytest.raises(SeedValidationError, match="missing required field"):
            seed_database(session, seed_dir=bad_dir)


def test_failed_seeding_rolls_back_transaction(temp_db_session_factory, tmp_path: Path) -> None:
    broken_dir = tmp_path / "broken_seed"
    shutil.copytree(DEFAULT_SEED_DIR, broken_dir)
    # Reference a non-existent venueId to trigger a ForeignKey IntegrityError mid-transaction
    events_text = (broken_dir / "events.json").read_text(encoding="utf-8")
    (broken_dir / "events.json").write_text(
        events_text.replace('"venueId": "V1"', '"venueId": "V_MISSING"', 1),
        encoding="utf-8",
    )

    with pytest.raises(Exception):
        with get_session(temp_db_session_factory) as session:
            seed_database(session, seed_dir=broken_dir)

    with get_session(temp_db_session_factory) as verify_session:
        assert verify_session.scalar(select(func.count(Festival.id))) == 0
        assert verify_session.scalar(select(func.count(Venue.id))) == 0
        assert verify_session.scalar(select(func.count(Event.id))) == 0


def test_reset_rollback_preserves_prior_data_on_failure(
    temp_db_session_factory, tmp_path: Path
) -> None:
    with get_session(temp_db_session_factory) as session:
        assert seed_database(session).status == "seeded"

    broken_dir = tmp_path / "broken_reset"
    shutil.copytree(DEFAULT_SEED_DIR, broken_dir)
    events_text = (broken_dir / "events.json").read_text(encoding="utf-8")
    (broken_dir / "events.json").write_text(
        events_text.replace('"venueId": "V1"', '"venueId": "V_MISSING"', 1),
        encoding="utf-8",
    )

    with pytest.raises(Exception):
        with get_session(temp_db_session_factory) as session:
            seed_database(session, seed_dir=broken_dir, reset=True)

    with get_session(temp_db_session_factory) as verify_session:
        assert verify_session.scalar(select(func.count(Festival.id))) == 1
        assert verify_session.scalar(select(func.count(Event.id))) == 30
