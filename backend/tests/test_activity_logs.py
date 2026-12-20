"""Tests for detailed Activity & Change Log recording across crisis and lifecycle actions."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.db.init_db import init_db
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app
from app.models import (
    ChangeLog,
    Event,
    Festival,
    ScheduleEntry,
    ScheduleVersion,
    Sponsor,
    Venue,
    Volunteer,
    VolunteerAssignment,
    VolunteerAvailability,
)


@pytest.fixture()
def audit_client(tmp_path: Path):
    """Isolated deterministic DB for testing detailed ChangeLog entries."""
    db_path = tmp_path / "audit_logs_test.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)

    with get_session(fac) as s:
        s.add(
            Festival(
                id="FEST-LOG",
                name="Audit Log Test Fest",
                edition="1st",
                start_date=date(2026, 12, 19),
                end_date=date(2026, 12, 21),
                total_attendees=400,
                initial_budget=Decimal("500000.00"),
                currency="INR",
            )
        )
        s.add_all([
            Venue(id="V1", festival_id="FEST-LOG", name="Main Hall", venue_type="Indoor", capacity=500, status="Open", floor="A", facilities=[]),
            Venue(id="V2", festival_id="FEST-LOG", name="Conf Room C", venue_type="Indoor", capacity=300, status="Open", floor="B", facilities=[]),
        ])
        s.add_all([
            Event(id="E01", festival_id="FEST-LOG", name="Keynote", category="Keynote", speaker="A", expected_attendees=100, original_budget=Decimal("50000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=1, required_facilities=[]),
            Event(id="E02", festival_id="FEST-LOG", name="Debate Finals", category="Tech", speaker="B", expected_attendees=100, original_budget=Decimal("80000"), target_volunteers=2, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=1, required_facilities=[]),
            Event(id="E03", festival_id="FEST-LOG", name="Robotics Expo", category="Tech", speaker="C", expected_attendees=100, original_budget=Decimal("100000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=2, required_facilities=[]),
            Event(id="E04", festival_id="FEST-LOG", name="Late Concert", category="Cultural", speaker="D", expected_attendees=100, original_budget=Decimal("150000"), target_volunteers=1, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=4, required_facilities=[]),
        ])
        s.add(Sponsor(id="S1", festival_id="FEST-LOG", name="VoltEnergy", tier="Title", contribution=Decimal("75000"), status="Confirmed"))
        s.add_all([
            Volunteer(id="VOL-01", festival_id="FEST-LOG", name="Aarav Sharma", role="Stage Ops", skills=[], phone="0", status="Active"),
            Volunteer(id="VOL-02", festival_id="FEST-LOG", name="Diya Verma", role="Tech Support", skills=[], phone="0", status="Active"),
            Volunteer(id="VOL-03", festival_id="FEST-LOG", name="Arjun Kulkarni", role="Security", skills=[], phone="0", status="Active"),
        ])
        for vid in ("VOL-01", "VOL-02", "VOL-03"):
            s.add(VolunteerAvailability(volunteer_id=vid, day_number=1, start_time=time(8, 0), end_time=time(22, 0), availability_status="Available"))
        s.flush()

        sv1 = ScheduleVersion(festival_id="FEST-LOG", version_number=1, status="Active", change_summary="Baseline")
        s.add(sv1)
        s.flush()

        se1 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E01", venue_id="V1", day_number=1, start_time=time(9, 0), end_time=time(10, 0), status="Completed", planned_cost=Decimal("50000"))
        se2 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E02", venue_id="V2", day_number=1, start_time=time(11, 0), end_time=time(12, 0), status="Scheduled", planned_cost=Decimal("80000"))
        se3 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E03", venue_id="V1", day_number=1, start_time=time(14, 0), end_time=time(15, 0), status="Scheduled", planned_cost=Decimal("100000"))
        se4 = ScheduleEntry(schedule_version_id=sv1.id, event_id="E04", venue_id="V1", day_number=1, start_time=time(17, 0), end_time=time(18, 0), status="Scheduled", planned_cost=Decimal("150000"))
        s.add_all([se1, se2, se3, se4])
        s.flush()

        s.add_all([
            VolunteerAssignment(schedule_entry_id=se1.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Completed"),
            VolunteerAssignment(schedule_entry_id=se2.id, volunteer_id="VOL-01", assigned_role="Stage Ops", assignment_status="Assigned"),
            VolunteerAssignment(schedule_entry_id=se2.id, volunteer_id="VOL-02", assigned_role="Tech Support", assignment_status="Assigned"),
            VolunteerAssignment(schedule_entry_id=se3.id, volunteer_id="VOL-03", assigned_role="Security", assignment_status="Assigned"),
            VolunteerAssignment(schedule_entry_id=se4.id, volunteer_id="VOL-03", assigned_role="Security", assignment_status="Assigned"),
        ])
        # Historical minimal log (backward-compatibility check)
        s.add(
            ChangeLog(
                festival_id="FEST-LOG",
                schedule_version_id=sv1.id,
                event_id=None,
                change_type="System",
                previous_state=None,
                new_state={"title": "Baseline imported", "impact": "Schedule v1"},
                reason="Initial baseline schedule imported from seed_data",
            )
        )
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


def test_venue_closure_and_event_reschedule_logs(audit_client: TestClient) -> None:
    res = audit_client.post(
        "/api/crises",
        json={
            "crisis_type": "VenueClosure",
            "description": "Close Conf Room C for maintenance",
            "affected_venue_ids": ["V2"],
        },
    )
    assert res.status_code == 200
    logs = audit_client.get("/api/logs").json()

    vc_log = next(l for l in logs if l["change_type"] == "VenueClosure")
    assert vc_log["new_state"]["venue_changes"][0]["venue_id"] == "V2"
    assert vc_log["new_state"]["venue_changes"][0]["venue_name"] == "Conf Room C"
    assert vc_log["new_state"]["venue_changes"][0]["previous_status"] == "Open"
    assert vc_log["new_state"]["venue_changes"][0]["new_status"] == "Closed"
    assert vc_log["new_state"]["venue_changes"][0]["affected_events"][0]["event_id"] == "E02"

    resched_logs = [l for l in logs if l["change_type"] == "EventRescheduled"]
    # E02 moved from V2 -> V1; E01 (Completed) must not be rescheduled
    assert any(l["event_id"] == "E02" for l in resched_logs)
    assert all(l["event_id"] != "E01" for l in resched_logs)
    e02_log = next(l for l in resched_logs if l["event_id"] == "E02")
    assert e02_log["previous_state"]["venue_id"] == "V2"
    assert e02_log["previous_state"]["venue_name"] == "Conf Room C"
    assert e02_log["new_state"]["venue_id"] == "V1"
    assert e02_log["new_state"]["venue_name"] == "Main Hall"
    assert e02_log["new_state"]["event_name"] == "Debate Finals"

    # Retained volunteers on E02 are marked 'retained', never falsely 'reassigned'
    vol_changes = e02_log["new_state"]["volunteer_changes"]
    assert all(vc["action"] != "reassigned" for vc in vol_changes if vc["previous_event_id"] == "E02" and vc["new_event_id"] == "E02")


def test_event_lifecycle_completion_and_cancellation_logs(audit_client: TestClient) -> None:
    assert audit_client.patch("/api/events/E03/status", json={"status": "Ongoing"}).status_code == 200
    assert audit_client.patch("/api/events/E03/status", json={"status": "Completed"}).status_code == 200
    assert audit_client.patch("/api/events/E04/status", json={"status": "Cancelled", "reason": "Artist ill"}).status_code == 200

    logs = audit_client.get("/api/logs").json()
    comp_log = next(l for l in logs if l["change_type"] == "Completed" and l["event_id"] == "E03")
    assert comp_log["previous_state"]["status"] == "Ongoing"
    assert comp_log["new_state"]["status"] == "Completed"
    assert comp_log["new_state"]["volunteer_changes"][0]["volunteer_id"] == "VOL-03"
    assert comp_log["new_state"]["volunteer_changes"][0]["previous_assignment_status"] == "Assigned"
    assert comp_log["new_state"]["volunteer_changes"][0]["new_assignment_status"] == "Completed"
    assert comp_log["new_state"]["volunteer_changes"][0]["released"] is False

    cancel_log = next(l for l in logs if l["change_type"] == "EventCancelled" and l["event_id"] == "E04")
    assert cancel_log["previous_state"]["status"] == "Scheduled"
    assert cancel_log["new_state"]["status"] == "Cancelled"
    assert cancel_log["new_state"]["volunteer_changes"][0]["volunteer_id"] == "VOL-03"
    assert cancel_log["new_state"]["volunteer_changes"][0]["new_assignment_status"] == "Cancelled"
    assert cancel_log["new_state"]["volunteer_changes"][0]["released"] is True


def test_sponsor_withdrawal_budget_reduction_and_failed_crisis(audit_client: TestClient) -> None:
    # 1. Sponsor withdrawal (S1 = 75,000 -> 500,000 to 425,000)
    r1 = audit_client.post(
        "/api/crises",
        json={"crisis_type": "SponsorWithdrawal", "description": "VoltEnergy pulled out", "affected_sponsor_id": "S1"},
    )
    assert r1.status_code == 200

    # 2. Budget reduction to 200,000 (drops E04 or E03, logs volunteer release/reassignment)
    r2 = audit_client.post(
        "/api/crises",
        json={"crisis_type": "BudgetReduction", "description": "Emergency cut to 2L", "revised_budget": 200000},
    )
    assert r2.status_code == 200

    logs = audit_client.get("/api/logs").json()
    sw_log = next(l for l in logs if l["change_type"] == "SponsorWithdrawal")
    bc1 = sw_log["new_state"]["budget_changes"]
    assert bc1["previous_budget"] == "500000.00"
    assert bc1["new_budget"] == "425000.00"
    assert bc1["change_amount"] == "-75000.00"
    assert bc1["sponsor_id"] == "S1"
    assert bc1["sponsor_name"] == "VoltEnergy"
    assert bc1["withdrawal_amount"] == "75000.00"

    br_log = next(l for l in logs if l["change_type"] == "BudgetReduction")
    bc2 = br_log["new_state"]["budget_changes"]
    assert Decimal(bc2["previous_budget"]) == Decimal("425000.00")
    assert Decimal(bc2["new_budget"]) == Decimal("200000.00")
    assert Decimal(bc2["change_amount"]) == Decimal("-225000.00")
    # Budget cut dropped at least one event and recorded volunteer release
    assert any(vc["action"] == "released" for vc in br_log["new_state"]["volunteer_changes"])

    # 3. Failed crisis (budget below Completed E01=50,000) must NOT add any logs
    log_count_before = len(logs)
    r_fail = audit_client.post(
        "/api/crises",
        json={"crisis_type": "BudgetReduction", "description": "Impossible 1000 cap", "revised_budget": 1000},
    )
    assert r_fail.status_code == 409
    logs_after = audit_client.get("/api/logs").json()
    assert len(logs_after) == log_count_before

    # 4. Historical System log remains readable and no duplicate IDs exist
    assert any(l["change_type"] == "System" for l in logs_after)
    assert len({l["id"] for l in logs_after}) == len(logs_after)
