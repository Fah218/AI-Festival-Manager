"""Focused tests for PATCH /api/events/{event_id}/status lifecycle transitions."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.deps import get_db
from app.db.init_db import init_db
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app
from app.models import (
    ChangeLog,
    Event,
    Festival,
    FinancialTransaction,
    ScheduleEntry,
    ScheduleVersion,
    Venue,
    Volunteer,
    VolunteerAssignment,
    VolunteerAvailability,
)


@pytest.fixture()
def event_status_client(tmp_path: Path):
    db_path = tmp_path / "event_status_test.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)

    with get_session(fac) as s:
        s.add(
            Festival(
                id="FEST-ES",
                name="Status Test Fest",
                edition="1st",
                start_date=date(2026, 12, 19),
                end_date=date(2026, 12, 21),
                total_attendees=300,
                initial_budget=Decimal("500000.00"),
                currency="INR",
            )
        )
        s.add(
            Venue(
                id="V1",
                festival_id="FEST-ES",
                name="Main Hall",
                venue_type="Indoor",
                capacity=500,
                status="Open",
                floor="A",
                facilities=[],
            )
        )
        s.add_all([
            Event(id="E01", festival_id="FEST-ES", name="Done Event", category="Keynote", speaker="A", expected_attendees=100, original_budget=Decimal("10000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=1, required_facilities=[]),
            Event(id="E05", festival_id="FEST-ES", name="Scheduled A", category="Tech", speaker="B", expected_attendees=100, original_budget=Decimal("20000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=2, required_facilities=[]),
            Event(id="E06", festival_id="FEST-ES", name="Scheduled B", category="Workshop", speaker="C", expected_attendees=100, original_budget=Decimal("15000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=3, required_facilities=[]),
        ])
        s.add(Volunteer(id="VOL-01", festival_id="FEST-ES", name="V1", role="Stage Ops", skills=[], phone="0", status="Active"))
        s.add(VolunteerAvailability(volunteer_id="VOL-01", day_number=1, start_time=time(8, 0), end_time=time(22, 0), availability_status="Available"))
        s.flush()

        sv1 = ScheduleVersion(festival_id="FEST-ES", version_number=1, status="Active", change_summary="Base")
        s.add(sv1)
        s.flush()

        se1 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E01", venue_id="V1", day_number=1, start_time=time(9, 0), end_time=time(10, 0), status="Completed", planned_cost=Decimal("10000"))
        se5 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E05", venue_id="V1", day_number=1, start_time=time(11, 0), end_time=time(12, 0), status="Scheduled", planned_cost=Decimal("20000"))
        se6 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E06", venue_id="V1", day_number=1, start_time=time(14, 0), end_time=time(15, 0), status="Scheduled", planned_cost=Decimal("15000"))
        s.add_all([se1, se5, se6])
        s.flush()

        s.add_all([
            VolunteerAssignment(schedule_entry_id=se5.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Assigned"),
            VolunteerAssignment(schedule_entry_id=se6.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Assigned"),
        ])
        s.commit()

    def override_get_db():
        with get_session(fac) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client, fac
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_valid_transitions_and_activity_logs(event_status_client) -> None:
    client, fac = event_status_client

    # 1. Scheduled -> Ongoing
    r1 = client.patch("/api/events/E05/status", json={"status": "Ongoing"})
    assert r1.status_code == 200
    assert r1.json()["event"]["status"] == "Ongoing"

    # 2. Ongoing -> Completed
    r2 = client.patch("/api/events/E05/status", json={"status": "Completed"})
    assert r2.status_code == 200
    assert r2.json()["event"]["status"] == "Completed"

    # 3. Scheduled -> Cancelled (releases venue & zeros planned_cost)
    r3 = client.patch("/api/events/E06/status", json={"status": "Cancelled", "reason": "Speaker unavailable"})
    assert r3.status_code == 200
    e06 = r3.json()["event"]
    assert e06["status"] == "Cancelled"
    assert e06["venue_id"] is None

    # GET /api/events and GET /api/logs parity
    events_by_id = {ev["id"]: ev for ev in client.get("/api/events").json()}
    assert events_by_id["E05"]["status"] == "Completed"
    assert events_by_id["E06"]["status"] == "Cancelled"
    assert events_by_id["E06"]["venue_id"] is None

    logs = client.get("/api/logs").json()
    assert len(logs) == 3
    assert {l["change_type"] for l in logs} == {"EventStatusUpdated", "Completed", "EventCancelled"}

    with get_session(fac) as s:
        # No extra ScheduleVersion created for lifecycle transitions
        assert s.scalar(select(func.count(ScheduleVersion.id))) == 1
        # FinancialTransaction count unchanged after direct cancellation
        assert s.scalar(select(func.count(FinancialTransaction.id))) == 0
        # Active schedule planned-cost total excludes cancelled E06 (10,000 + 20,000 = 30,000)
        active_planned_sum = s.scalar(
            select(func.sum(ScheduleEntry.planned_cost)).where(ScheduleEntry.status != "Cancelled")
        )
        assert active_planned_sum == Decimal("30000.00")

        e06_entry = s.scalar(select(ScheduleEntry).where(ScheduleEntry.event_id == "E06"))
        assert e06_entry is not None and e06_entry.planned_cost == Decimal("0.00")
        e05_va = s.scalar(
            select(VolunteerAssignment)
            .join(ScheduleEntry, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
            .where(ScheduleEntry.event_id == "E05")
        )
        assert e05_va is not None and e05_va.assignment_status == "Completed"
        e06_va = s.scalar(
            select(VolunteerAssignment)
            .join(ScheduleEntry, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
            .where(ScheduleEntry.event_id == "E06")
        )
        assert e06_va is not None and e06_va.assignment_status == "Cancelled"
        assert s.scalar(select(func.count(ChangeLog.id))) == 3


def test_invalid_transitions_and_completed_immutability(event_status_client) -> None:
    client, _ = event_status_client

    # Completed event E01 is immutable
    r_comp = client.patch("/api/events/E01/status", json={"status": "Ongoing"})
    assert r_comp.status_code == 400
    assert "immutable" in r_comp.json()["detail"].lower()

    # Scheduled -> Completed directly is rejected
    r_skip = client.patch("/api/events/E05/status", json={"status": "Completed"})
    assert r_skip.status_code == 400

    # Ongoing -> Cancelled is rejected
    r_ong = client.patch("/api/events/E05/status", json={"status": "Ongoing"})
    assert r_ong.status_code == 200
    r_ong_cancel = client.patch("/api/events/E05/status", json={"status": "Cancelled"})
    assert r_ong_cancel.status_code == 400

    # Cancelled -> Cancelled is rejected
    r_cancel = client.patch("/api/events/E06/status", json={"status": "Cancelled"})
    assert r_cancel.status_code == 200
    r_recancel = client.patch("/api/events/E06/status", json={"status": "Cancelled"})
    assert r_recancel.status_code == 400

    # Non-existent event -> 404
    r_404 = client.patch("/api/events/E999/status", json={"status": "Ongoing"})
    assert r_404.status_code == 404


def test_cancel_validation_failure_rolls_back(event_status_client, monkeypatch: pytest.MonkeyPatch) -> None:
    client, fac = event_status_client
    from app.services.scheduler.types import ValidationResult, ValidationViolation
    import app.services.event_service as ev_svc

    monkeypatch.setattr(
        ev_svc,
        "validate_schedule",
        lambda *_args, **_kwargs: ValidationResult(
            is_valid=False,
            violations=(ValidationViolation(violation_type="TEST_FAIL", explanation="Simulated validation failure"),),
        ),
    )

    r_fail = client.patch("/api/events/E06/status", json={"status": "Cancelled"})
    assert r_fail.status_code == 400

    with get_session(fac) as s:
        e06 = s.scalar(select(ScheduleEntry).where(ScheduleEntry.event_id == "E06"))
        assert e06 is not None and e06.status == "Scheduled"
        assert e06.venue_id == "V1"
        assert e06.planned_cost == Decimal("15000.00")
