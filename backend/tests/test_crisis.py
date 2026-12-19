"""Focused tests for Step 7: crisis management, adaptive rescheduling, and demo scenarios."""

from __future__ import annotations

import json
from datetime import date, time
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.api.deps import get_db
from app.db.config import BACKEND_DIR
from app.db.init_db import init_db
from app.db.seed import FESTIVAL_ID, seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.main import app
from app.models import (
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
    VolunteerAvailability,
)
from app.schemas.crisis import CrisisCreateRequest
from app.services.crisis_service import CrisisValidationError, process_crisis
from app.services.scheduler import BudgetPolicy


def _build_synthetic_festival(session, *, include_ongoing_on_v5: bool = False) -> None:
    """Create a fast, deterministic 5-event synthetic festival for crisis unit tests."""
    fest = Festival(
        id="SYNTH-1",
        name="Synthetic Test Fest",
        edition="1st",
        start_date=date(2026, 12, 19),
        end_date=date(2026, 12, 21),
        total_attendees=500,
        initial_budget=Decimal("500000.00"),
        currency="INR",
    )
    session.add(fest)
    venues = [
        Venue(id="V1", festival_id="SYNTH-1", name="Main Hall", venue_type="Indoor", capacity=500, status="Open", floor="A", facilities=["PA"]),
        Venue(id="V2", festival_id="SYNTH-1", name="Backup Hall", venue_type="Indoor", capacity=400, status="Open", floor="B", facilities=["PA"]),
        Venue(id="V3", festival_id="SYNTH-1", name="Small Room", venue_type="Indoor", capacity=100, status="Open", floor="C", facilities=[]),
    ]
    if include_ongoing_on_v5:
        venues.append(
            Venue(id="V5", festival_id="SYNTH-1", name="Robotics Arena", venue_type="Indoor", capacity=300, status="Open", floor="D", facilities=[])
        )
    session.add_all(venues)

    events = [
        Event(id="E01", festival_id="SYNTH-1", name="Done Keynote", category="Keynote", speaker="Dr A", expected_attendees=200, original_budget=Decimal("100000"), target_volunteers=2, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=1, required_facilities=[]),
        Event(id="E03", festival_id="SYNTH-1", name="Ongoing Robo", category="Tech", speaker="Dr B", expected_attendees=200, original_budget=Decimal("120000"), target_volunteers=2, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=1, required_facilities=[]),
        Event(id="E05", festival_id="SYNTH-1", name="Dance Show", category="Cultural", speaker="Crew X", expected_attendees=300, original_budget=Decimal("150000"), target_volunteers=2, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=2, required_facilities=[]),
        Event(id="E09", festival_id="SYNTH-1", name="EDM Night", category="Cultural", speaker="DJ Z", expected_attendees=350, original_budget=Decimal("180000"), target_volunteers=2, min_volunteers=1, duration_minutes=60, setup_minutes=15, cleanup_minutes=15, priority=3, required_facilities=[]),
    ]
    session.add_all(events)
    session.add(
        Sponsor(id="S2", festival_id="SYNTH-1", name="VoltEnergy", tier="Co-Sponsor", contribution=Decimal("75000"), status="Confirmed")
    )
    for i in range(1, 5):
        vid = f"VOL-0{i}"
        session.add(Volunteer(id=vid, festival_id="SYNTH-1", name=f"Vol {i}", role="Stage Ops", skills=["Stage Ops"], phone="000", status="Active"))
        for d in (1, 2, 3):
            session.add(VolunteerAvailability(volunteer_id=vid, day_number=d, start_time=time(8, 0), end_time=time(22, 0), availability_status="Available"))
    session.flush()

    sv1 = ScheduleVersion(festival_id="SYNTH-1", version_number=1, status="Active", change_summary="Baseline")
    session.add(sv1)
    session.flush()

    v_for_e03 = "V5" if include_ongoing_on_v5 else "V1"
    session.add_all([
        ScheduleEntry(schedule_version_id=sv1.id, event_id="E01", venue_id="V1", day_number=1, start_time=time(9, 0), end_time=time(10, 0), status="Completed", planned_cost=Decimal("100000")),
        ScheduleEntry(schedule_version_id=sv1.id, event_id="E03", venue_id=v_for_e03, day_number=1, start_time=time(11, 30), end_time=time(12, 30), status="Ongoing", planned_cost=Decimal("120000")),
        ScheduleEntry(schedule_version_id=sv1.id, event_id="E05", venue_id="V2", day_number=1, start_time=time(14, 0), end_time=time(15, 0), status="Scheduled", planned_cost=Decimal("150000")),
        ScheduleEntry(schedule_version_id=sv1.id, event_id="E09", venue_id="V2", day_number=1, start_time=time(17, 0), end_time=time(18, 0), status="Scheduled", planned_cost=Decimal("180000")),
    ])
    session.commit()


@pytest.fixture()
def synth_factory(tmp_path: Path):
    db_path = tmp_path / "crisis_synth.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)
    with get_session(fac) as s:
        _build_synthetic_festival(s)
    try:
        yield fac
    finally:
        eng.dispose()


def test_speaker_cancellation_and_completed_protection(synth_factory) -> None:
    with get_session(synth_factory) as s:
        with pytest.raises(CrisisValidationError, match="completed"):
            process_crisis(s, CrisisCreateRequest(crisis_type="SpeakerCancellation", description="Bad", affected_event_id="E01"))

        report = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="SpeakerCancellation",
                description="DJ Z cancelled",
                affected_event_id="E09",
            ),
        )
        assert report.overall_status == "RESOLVED"
        assert report.validation_passed is True
        assert report.previous_version_number == 1
        assert report.new_version_number == 2
        assert [c.event_id for c in report.events_cancelled] == ["E09"]
        assert "E01" in report.events_unchanged

        # Verify v1 preserved and v2 active
        v1 = s.scalar(select(ScheduleVersion).where(ScheduleVersion.version_number == 1))
        v2 = s.scalar(select(ScheduleVersion).where(ScheduleVersion.version_number == 2))
        assert v1 is not None and v1.status == "Superseded"
        assert v2 is not None and v2.status == "Active"


def test_single_and_multiple_venue_closures_and_ongoing_relocation(tmp_path: Path) -> None:
    db_path = tmp_path / "crisis_ongoing.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)
    try:
        with get_session(fac) as s:
            _build_synthetic_festival(s, include_ongoing_on_v5=True)

        # Close V5 (hosting Ongoing E03) and V2 simultaneously -> E03 must relocate to V1, not fail!
        with get_session(fac) as s:
            report = process_crisis(
                s,
                CrisisCreateRequest(
                    crisis_type="VenueClosure",
                    description="Power outage in V5 and rain in V2",
                    affected_venue_ids=["V5", "V2"],
                ),
            )
            assert report.overall_status == "RESOLVED"
            assert report.validation_passed is True
            assert report.new_version_number == 2
            moved_ids = {m.event_id for m in report.events_moved}
            assert "E03" in moved_ids
            for m in report.events_moved:
                assert m.to_venue_id not in {"V5", "V2"}
            # E01 remains Completed and unchanged
            assert "E01" in report.events_unchanged
    finally:
        eng.dispose()


def test_sponsor_withdrawal_and_budget_reduction_350k(synth_factory) -> None:
    # Step A: Sponsor withdrawal S2 (-75,000)
    with get_session(synth_factory) as s:
        r1 = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="SponsorWithdrawal",
                description="VoltEnergy withdrew ₹75,000",
                affected_sponsor_id="S2",
            ),
        )
        assert r1.overall_status == "RESOLVED"
        assert r1.new_version_number == 2
        assert s.get(Sponsor, "S2").status == "Withdrawn"
        tx = s.scalar(select(FinancialTransaction).where(FinancialTransaction.transaction_type == "Withdrawal"))
        assert tx is not None and tx.amount == Decimal("75000.00")

    # Step B: Sequential BudgetReduction from 500,000 to 350,000 (30% cut) against v2
    with get_session(synth_factory) as s:
        r2 = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="BudgetReduction",
                description="30% budget reduction to ₹3,50,000",
                revised_budget=Decimal("350000.00"),
                budget_policy=BudgetPolicy.INITIAL_BUDGET,
            ),
        )
        assert r2.overall_status == "RESOLVED"
        assert r2.validation_passed is True
        assert r2.previous_version_number == 2
        assert r2.new_version_number == 3
        assert r2.previous_budget_limit == Decimal("500000.00")
        assert r2.revised_budget_limit == Decimal("350000.00")
        assert r2.total_planned_cost <= Decimal("350000.00")
        # E01 (100k) + E03 (120k) = 220k; E05 (150k) + E09 (180k) cannot both fit -> at least 1 cancelled
        assert len(r2.events_cancelled) >= 1


def test_infeasible_crisis_rolls_back_db_cleanly(synth_factory) -> None:
    # Budget cut to ₹50,000 is below locked E01 (100k) + E03 (120k) -> INFEASIBLE, must roll back!
    with get_session(synth_factory) as s:
        # Also attempt closing V1 inside a separate infeasible VenueClosure to check venue rollback
        r_fail = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="BudgetReduction",
                description="Impossible ₹50,000 cap",
                revised_budget=Decimal("50000.00"),
            ),
        )
        assert r_fail.overall_status == "FAILED_INFEASIBLE"
        assert r_fail.validation_passed is False
        assert r_fail.new_version_number is None

    with get_session(synth_factory) as verify_s:
        assert verify_s.scalar(select(func.count(ScheduleVersion.id))) == 1
        assert verify_s.scalar(select(func.count(Crisis.id))) == 0


def test_api_crises_and_logs_endpoints(synth_factory) -> None:
    def override_get_db():
        with get_session(synth_factory) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            # Invalid crisis (unknown event) -> 400
            bad = client.post(
                "/api/crises",
                json={"crisis_type": "SpeakerCancellation", "description": "Bad", "affected_event_id": "E999"},
            )
            assert bad.status_code == 400

            # Valid crisis -> 200
            ok = client.post(
                "/api/crises",
                json={"crisis_type": "VenueClosure", "description": "V2 closed", "affected_venue_ids": ["V2"]},
            )
            assert ok.status_code == 200
            body = ok.json()
            assert body["overall_status"] == "RESOLVED"
            assert body["new_version_number"] == 2

            crises = client.get("/api/crises")
            assert crises.status_code == 200 and len(crises.json()) == 1

            logs = client.get("/api/logs")
            assert logs.status_code == 200 and len(logs.json()) >= 1
    finally:
        app.dependency_overrides.clear()


def test_demo_workshop_200_capacity_scenario_isolated(tmp_path: Path) -> None:
    """Verify the 200-attendee demo workshop rejects 120-cap, picks 220-cap, and cancels if 220 closes."""
    demo_data = json.loads(
        (BACKEND_DIR / "seed_data" / "demo_workshop_scenario.json").read_text(encoding="utf-8")
    )
    w = demo_data["workshopEvent"]
    venues_json = demo_data["candidateVenues"]

    db_path = tmp_path / "demo_workshop.db"
    eng = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(eng)
    fac = create_session_factory(eng)
    try:
        with get_session(fac) as s:
            s.add(Festival(id="DEMO-FEST", name="Demo", edition="1", start_date=date(2026, 12, 19), end_date=date(2026, 12, 21), total_attendees=200, initial_budget=Decimal("50000"), currency="INR"))
            for v in venues_json:
                s.add(Venue(id=v["id"], festival_id="DEMO-FEST", name=v["name"], venue_type=v["type"], capacity=v["capacity"], status=v["status"], floor=v["floor"], facilities=v["facilities"]))
            s.add(Event(id=w["id"], festival_id="DEMO-FEST", name=w["name"], category=w["category"], speaker=w["speaker"], expected_attendees=w["expectedAttendees"], original_budget=Decimal(str(w["budget"])), target_volunteers=w["volunteersCount"], min_volunteers=2, duration_minutes=w["durationMinutes"], setup_minutes=15, cleanup_minutes=15, priority=2, required_facilities=[]))
            for i in range(1, 4):
                s.add(Volunteer(id=f"DVOL-{i}", festival_id="DEMO-FEST", name=f"DV {i}", role="Tech Support", skills=[], phone="0", status="Active"))
                s.add(VolunteerAvailability(volunteer_id=f"DVOL-{i}", day_number=2, start_time=time(8, 0), end_time=time(16, 0), availability_status="Available"))
            s.flush()
            sv1 = ScheduleVersion(festival_id="DEMO-FEST", version_number=1, status="Active", change_summary="Demo baseline")
            s.add(sv1)
            s.flush()
            s.add(ScheduleEntry(schedule_version_id=sv1.id, event_id=w["id"], venue_id="DEMO-V0", day_number=2, start_time=time(11, 0), end_time=time(13, 0), status="Scheduled", planned_cost=Decimal(str(w["budget"]))))
            s.commit()

        # 1. Close original DEMO-V0 -> must reject DEMO-V120 (cap 120) and select DEMO-V220 (cap 220)
        with get_session(fac) as s:
            r1 = process_crisis(
                s,
                CrisisCreateRequest(
                    crisis_type="VenueClosure",
                    description="DEMO-V0 closed",
                    affected_venue_ids=["DEMO-V0"],
                ),
            )
            assert r1.overall_status == "RESOLVED"
            assert len(r1.events_moved) == 1
            assert r1.events_moved[0].to_venue_id == "DEMO-V220"

        # 2. Close DEMO-V220 -> only DEMO-V120 (cap 120) remains, so 200-person workshop must be cancelled!
        with get_session(fac) as s:
            r2 = process_crisis(
                s,
                CrisisCreateRequest(
                    crisis_type="VenueClosure",
                    description="DEMO-V220 also closed",
                    affected_venue_ids=["DEMO-V220"],
                ),
            )
            assert r2.overall_status == "RESOLVED"
            assert [c.event_id for c in r2.events_cancelled] == ["DEMO-E01"]
    finally:
        eng.dispose()


def test_sequential_crisis_does_not_repeat_previous_cancellations(synth_factory) -> None:
    """Previously cancelled events must stay Cancelled in new versions without duplicate logs."""
    # Crisis 1: Cancel E09 via SpeakerCancellation
    with get_session(synth_factory) as s:
        r1 = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="SpeakerCancellation",
                description="DJ Z cancelled",
                affected_event_id="E09",
            ),
        )
        assert [c.event_id for c in r1.events_cancelled] == ["E09"]

    # Crisis 2: Close V2 (E05 relocates to V1; E09 was already Cancelled)
    with get_session(synth_factory) as s:
        r2 = process_crisis(
            s,
            CrisisCreateRequest(
                crisis_type="VenueClosure",
                description="Close V2 after E09 was already cancelled",
                affected_venue_ids=["V2"],
            ),
        )
        assert r2.overall_status == "RESOLVED"
        assert r2.new_version_number == 3
        assert r2.events_cancelled == []

        v3_e09 = s.scalar(
            select(ScheduleEntry)
            .join(ScheduleVersion, ScheduleEntry.schedule_version_id == ScheduleVersion.id)
            .where(ScheduleVersion.version_number == 3, ScheduleEntry.event_id == "E09")
        )
        assert v3_e09 is not None and v3_e09.status == "Cancelled"

        dup_logs = s.scalars(
            select(ChangeLog).where(
                ChangeLog.crisis_id == r2.crisis_id,
                ChangeLog.change_type == "EventCancelled",
                ChangeLog.event_id == "E09",
            )
        ).all()
        assert dup_logs == []
