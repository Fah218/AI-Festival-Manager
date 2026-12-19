"""Focused model-level tests for Festival.AI SQLAlchemy 2.0 schema."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Base,
    BudgetCategory,
    ChangeLog,
    Crisis,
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
def mem_session():
    """Ephemeral in-memory SQLite session strictly for verifying DDL and constraints."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_conn, _conn_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    engine.dispose()


def _seed_minimal_festival(session: Session) -> Festival:
    fest = Festival(
        id="FEST-2026",
        name="TECHPULSE & CULTURE FEST 2026",
        edition="14th Annual Edition",
        start_date=date(2026, 12, 19),
        end_date=date(2026, 12, 21),
        total_attendees=5000,
        initial_budget=Decimal("500000.00"),
        currency="INR",
    )
    session.add(fest)
    session.flush()
    return fest


def test_all_models_registered_in_metadata() -> None:
    expected_tables = {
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
    assert expected_tables.issubset(set(Base.metadata.tables.keys()))


def test_foreign_keys_and_relationships_defined() -> None:
    event_fks = {fk.column.table.name for fk in Event.__table__.foreign_keys}
    assert event_fks == {"festivals"}

    entry_fks = {fk.column.table.name for fk in ScheduleEntry.__table__.foreign_keys}
    assert entry_fks == {"schedule_versions", "events", "venues"}

    assign_fks = {fk.column.table.name for fk in VolunteerAssignment.__table__.foreign_keys}
    assert assign_fks == {"schedule_entries", "volunteers"}

    log_fks = {fk.column.table.name for fk in ChangeLog.__table__.foreign_keys}
    assert log_fks == {"festivals", "schedule_versions", "crises", "events"}


def test_nullable_and_required_fields() -> None:
    assert ScheduleEntry.__table__.c.venue_id.nullable is True
    assert ScheduleEntry.__table__.c.cancellation_reason.nullable is True
    assert Event.__table__.c.duration_minutes.nullable is True
    assert Event.__table__.c.priority.nullable is True
    assert Venue.__table__.c.operating_cost.nullable is True
    assert Crisis.__table__.c.affected_event_id.nullable is True
    assert Festival.__table__.c.name.nullable is False
    assert Event.__table__.c.original_budget.nullable is False


def test_venue_positive_capacity_and_monetary_constraints(mem_session: Session) -> None:
    _seed_minimal_festival(mem_session)

    bad_venue = Venue(
        id="V_BAD",
        festival_id="FEST-2026",
        name="Zero Hall",
        venue_type="Indoor",
        capacity=0,
        status="Open",
        floor="Block A",
        facilities=[],
    )
    mem_session.add(bad_venue)
    with pytest.raises(IntegrityError):
        mem_session.flush()
    mem_session.rollback()

    _seed_minimal_festival(mem_session)
    bad_event = Event(
        id="E_BAD",
        festival_id="FEST-2026",
        name="Negative Cost Event",
        category="Tech",
        speaker="Test",
        expected_attendees=100,
        original_budget=Decimal("-10.00"),
        target_volunteers=2,
    )
    mem_session.add(bad_event)
    with pytest.raises(IntegrityError):
        mem_session.flush()


def test_volunteer_availability_rejects_invalid_time_window(mem_session: Session) -> None:
    _seed_minimal_festival(mem_session)
    vol = Volunteer(
        id="VOL-01",
        festival_id="FEST-2026",
        name="Aarav Sharma",
        role="Stage Ops",
        skills=["Audio", "Rigging"],
        phone="+91 9810000000",
        status="Active",
    )
    mem_session.add(vol)
    mem_session.flush()

    bad_avail = VolunteerAvailability(
        volunteer_id="VOL-01",
        day_number=1,
        start_time=time(16, 0),
        end_time=time(8, 0),
        availability_status="Available",
    )
    mem_session.add(bad_avail)
    with pytest.raises(IntegrityError):
        mem_session.flush()


def test_schedule_version_uniqueness_and_history(mem_session: Session) -> None:
    _seed_minimal_festival(mem_session)
    v1 = Venue(
        id="V1",
        festival_id="FEST-2026",
        name="Main Auditorium",
        venue_type="Indoor",
        capacity=1500,
        status="Open",
        floor="Block A",
        facilities=["4K LED Wall"],
    )
    v2 = Venue(
        id="V2",
        festival_id="FEST-2026",
        name="Open Air Amphitheatre",
        venue_type="Outdoor",
        capacity=2000,
        status="Open",
        floor="Central Lawn",
        facilities=["Concert Rig"],
    )
    e1 = Event(
        id="E09",
        festival_id="FEST-2026",
        name="EDM Night: Neon Pulse",
        category="Cultural",
        speaker="DJ Zephyr",
        expected_attendees=1500,
        original_budget=Decimal("65000.00"),
        target_volunteers=6,
    )
    vol1 = Volunteer(
        id="VOL-01",
        festival_id="FEST-2026",
        name="Aarav Sharma",
        role="Stage Ops",
        skills=["Stage Rigging"],
        phone="+91 9810000000",
        status="Active",
    )
    mem_session.add_all([v1, v2, e1, vol1])
    mem_session.flush()

    sv1 = ScheduleVersion(
        festival_id="FEST-2026",
        version_number=1,
        status="Superseded",
        change_summary="Initial schedule",
    )
    mem_session.add(sv1)
    mem_session.flush()

    entry_v1 = ScheduleEntry(
        schedule_version_id=sv1.id,
        event_id="E09",
        venue_id="V2",
        day_number=1,
        start_time=time(19, 30),
        end_time=time(22, 0),
        status="Scheduled",
        planned_cost=Decimal("65000.00"),
    )
    mem_session.add(entry_v1)
    mem_session.flush()

    assign_v1 = VolunteerAssignment(
        schedule_entry_id=entry_v1.id,
        volunteer_id="VOL-01",
        assigned_role="Stage Ops",
        assignment_status="Assigned",
    )
    mem_session.add(assign_v1)
    mem_session.flush()

    # Duplicate active/same event in same schedule version must fail
    dup_entry = ScheduleEntry(
        schedule_version_id=sv1.id,
        event_id="E09",
        venue_id="V1",
        day_number=1,
        start_time=time(20, 0),
        end_time=time(22, 0),
        status="Scheduled",
        planned_cost=Decimal("65000.00"),
    )
    with pytest.raises(IntegrityError):
        with mem_session.begin_nested():
            mem_session.add(dup_entry)
            mem_session.flush()

    # New schedule version preserves history and allows new assignment
    sv2 = ScheduleVersion(
        festival_id="FEST-2026",
        version_number=2,
        status="Active",
        parent_version_id=sv1.id,
        change_summary="Moved E09 from V2 to V1 due to rain",
    )
    mem_session.add(sv2)
    mem_session.flush()

    entry_v2 = ScheduleEntry(
        schedule_version_id=sv2.id,
        event_id="E09",
        venue_id="V1",
        day_number=1,
        start_time=time(19, 30),
        end_time=time(22, 0),
        status="Scheduled",
        planned_cost=Decimal("65000.00"),
    )
    mem_session.add(entry_v2)
    mem_session.flush()

    assign_v2 = VolunteerAssignment(
        schedule_entry_id=entry_v2.id,
        volunteer_id="VOL-01",
        assigned_role="Stage Ops",
        assignment_status="Reassigned",
    )
    mem_session.add(assign_v2)
    mem_session.flush()

    assert len(mem_session.get(Volunteer, "VOL-01").assignments) == 2
    assert mem_session.get(ScheduleVersion, sv2.id).parent_version_id == sv1.id


def test_sponsor_budget_and_financial_ledger(mem_session: Session) -> None:
    _seed_minimal_festival(mem_session)
    sponsor = Sponsor(
        id="S2",
        festival_id="FEST-2026",
        name="VoltEnergy Drinks",
        tier="Co-Sponsor",
        contribution=Decimal("75000.00"),
        status="Confirmed",
    )
    cat = BudgetCategory(
        id="B1",
        festival_id="FEST-2026",
        category="Stage & Sound Production",
        allocated=Decimal("145000.00"),
        actual_spent=Decimal("112000.00"),
        status="On Track",
    )
    mem_session.add_all([sponsor, cat])
    mem_session.flush()

    tx = FinancialTransaction(
        festival_id="FEST-2026",
        sponsor_id="S2",
        transaction_type="SponsorFunding",
        transaction_status="Actual",
        amount=Decimal("75000.00"),
        description="VoltEnergy Drinks confirmed sponsorship",
    )
    crisis = Crisis(
        festival_id="FEST-2026",
        crisis_type="SponsorWithdrawal",
        description="VoltEnergy Drinks withdrew sponsorship",
        affected_sponsor_id="S2",
        budget_impact=Decimal("-75000.00"),
        status="Reported",
    )
    mem_session.add_all([tx, crisis])
    mem_session.flush()

    assert tx.id is not None
    assert crisis.id is not None
