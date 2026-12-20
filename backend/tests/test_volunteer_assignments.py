"""Tests for volunteer assignment API exposure, lifecycle updates, and crisis rescheduling."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.db.init_db import init_db
from app.db.seed import seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app
from app.models import (
    Event,
    Festival,
    ScheduleEntry,
    ScheduleVersion,
    Venue,
    Volunteer,
    VolunteerAssignment,
    VolunteerAvailability,
)


@pytest.fixture()
def seeded_client(tmp_path: Path):
    """Isolated seeded DB TestClient."""
    db_path = tmp_path / "vol_assign_seeded.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)

    with get_session(fac) as s:
        seed_database(s)

    def override_get_db():
        with get_session(fac) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


@pytest.fixture()
def lifecycle_client(tmp_path: Path):
    """Isolated minimal DB TestClient for status transitions and crisis rescheduling."""
    db_path = tmp_path / "vol_assign_lifecycle.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)

    with get_session(fac) as s:
        s.add(
            Festival(
                id="FEST-VA",
                name="Assignment Test Fest",
                edition="1st",
                start_date=date(2026, 12, 19),
                end_date=date(2026, 12, 21),
                total_attendees=300,
                initial_budget=Decimal("500000.00"),
                currency="INR",
            )
        )
        s.add_all([
            Venue(
                id="V1",
                festival_id="FEST-VA",
                name="Hall One",
                venue_type="Indoor",
                capacity=500,
                status="Open",
                floor="A",
                facilities=[],
            ),
            Venue(
                id="V2",
                festival_id="FEST-VA",
                name="Hall Two",
                venue_type="Indoor",
                capacity=500,
                status="Open",
                floor="B",
                facilities=[],
            ),
        ])
        s.add_all([
            Event(
                id="E01",
                festival_id="FEST-VA",
                name="Done Keynote",
                category="Keynote",
                speaker="A",
                expected_attendees=100,
                original_budget=Decimal("10000"),
                target_volunteers=1,
                min_volunteers=1,
                duration_minutes=60,
                setup_minutes=15,
                cleanup_minutes=15,
                priority=1,
                required_facilities=[],
            ),
            Event(
                id="E02",
                festival_id="FEST-VA",
                name="Active Workshop",
                category="Workshop",
                speaker="B",
                expected_attendees=100,
                original_budget=Decimal("15000"),
                target_volunteers=1,
                min_volunteers=1,
                duration_minutes=60,
                setup_minutes=15,
                cleanup_minutes=15,
                priority=2,
                required_facilities=[],
            ),
            Event(
                id="E03",
                festival_id="FEST-VA",
                name="Relocatable Panel",
                category="Tech",
                speaker="C",
                expected_attendees=100,
                original_budget=Decimal("12000"),
                target_volunteers=1,
                min_volunteers=1,
                duration_minutes=60,
                setup_minutes=15,
                cleanup_minutes=15,
                priority=3,
                required_facilities=[],
            ),
        ])
        s.add_all([
            Volunteer(id="VOL-01", festival_id="FEST-VA", name="Alice", role="Stage Ops", skills=["Audio"], phone="0", status="Active"),
            Volunteer(id="VOL-02", festival_id="FEST-VA", name="Bob", role="Tech Support", skills=["AV"], phone="0", status="Active"),
        ])
        s.add_all([
            VolunteerAvailability(volunteer_id="VOL-01", day_number=1, start_time=time(8, 0), end_time=time(20, 0), availability_status="Available"),
            VolunteerAvailability(volunteer_id="VOL-02", day_number=1, start_time=time(8, 0), end_time=time(20, 0), availability_status="Available"),
        ])
        s.flush()

        sv1 = ScheduleVersion(festival_id="FEST-VA", version_number=1, status="Active", change_summary="Base")
        s.add(sv1)
        s.flush()

        se1 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E01", venue_id="V1", day_number=1, start_time=time(9, 0), end_time=time(10, 0), status="Completed", planned_cost=Decimal("10000"))
        se2 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E02", venue_id="V1", day_number=1, start_time=time(11, 0), end_time=time(12, 0), status="Scheduled", planned_cost=Decimal("15000"))
        se3 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E03", venue_id="V2", day_number=1, start_time=time(14, 0), end_time=time(15, 0), status="Scheduled", planned_cost=Decimal("12000"))
        s.add_all([se1, se2, se3])
        s.flush()

        s.add_all([
            VolunteerAssignment(schedule_entry_id=se1.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Completed"),
            VolunteerAssignment(schedule_entry_id=se2.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Assigned"),
            VolunteerAssignment(schedule_entry_id=se3.id, volunteer_id="VOL-02", assigned_role="Tech Support", assignment_status="Assigned"),
        ])
        s.commit()

    def override_get_db():
        with get_session(fac) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        eng.dispose()


def test_seeded_events_and_volunteers_include_assignments(seeded_client: TestClient) -> None:
    events = seeded_client.get("/api/events").json()
    e01 = next(e for e in events if e["id"] == "E01")
    assert e01["assigned_volunteer_count"] == len(e01["assigned_volunteers"])
    assert e01["assigned_volunteer_count"] >= 1
    first_vol = e01["assigned_volunteers"][0]
    assert set(first_vol.keys()) == {"volunteer_id", "volunteer_name", "assigned_role", "assignment_status"}

    vol_detail = seeded_client.get(f"/api/volunteers/{first_vol['volunteer_id']}").json()
    assert "phone" not in vol_detail
    assert len(vol_detail["availabilities"]) >= 1
    assert any(ae["event_id"] == "E01" for ae in vol_detail["assigned_events"])


def test_event_completion_and_cancellation_update_assignments(lifecycle_client: TestClient) -> None:
    # Complete E02 (Scheduled -> Ongoing -> Completed)
    assert lifecycle_client.patch("/api/events/E02/status", json={"status": "Ongoing"}).status_code == 200
    assert lifecycle_client.patch("/api/events/E02/status", json={"status": "Completed"}).status_code == 200

    e02 = lifecycle_client.get("/api/events/E02").json()
    assert e02["assigned_volunteer_count"] == 1
    assert e02["assigned_volunteers"][0]["volunteer_id"] == "VOL-01"
    assert e02["assigned_volunteers"][0]["assignment_status"] == "Completed"

    # Cancel E03 (Scheduled -> Cancelled)
    assert lifecycle_client.patch("/api/events/E03/status", json={"status": "Cancelled", "reason": "Test cancel"}).status_code == 200

    e03 = lifecycle_client.get("/api/events/E03").json()
    assert e03["assigned_volunteer_count"] == 0
    assert e03["assigned_volunteers"][0]["assignment_status"] == "Cancelled"

    vol2 = lifecycle_client.get("/api/volunteers/VOL-02").json()
    assert vol2["assigned_events"][0]["event_id"] == "E03"
    assert vol2["assigned_events"][0]["assignment_status"] == "Cancelled"


def test_crisis_rescheduling_updates_assignments_and_preserves_completed(lifecycle_client: TestClient) -> None:
    # Close V2 where E03 is scheduled; E01 (Completed) must stay with VOL-01
    res = lifecycle_client.post(
        "/api/crises",
        json={
            "crisis_type": "VenueClosure",
            "description": "Close Hall Two",
            "affected_venue_ids": ["V2"],
        },
    )
    assert res.status_code == 200
    report = res.json()
    assert report["overall_status"] == "RESOLVED"
    assert report["new_version_number"] == 2

    e01 = lifecycle_client.get("/api/events/E01").json()
    assert e01["status"] == "Completed"
    assert e01["assigned_volunteers"][0]["volunteer_id"] == "VOL-01"
    assert e01["assigned_volunteers"][0]["assignment_status"] == "Completed"

    e03 = lifecycle_client.get("/api/events/E03").json()
    assert e03["venue_id"] == "V1"
    assert e03["assigned_volunteer_count"] >= 1
    assert all(v["assignment_status"] == "Assigned" for v in e03["assigned_volunteers"])
