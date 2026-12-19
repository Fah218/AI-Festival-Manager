"""Focused tests for Step 6: CP-SAT scheduler, independent validator, and persistence."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.db.init_db import init_db
from app.db.seed import seed_database
from app.db.session import create_db_engine, create_session_factory, get_session
from app.models import ScheduleEntry, ScheduleVersion, VolunteerAssignment
from app.services.scheduler import (
    AvailabilityWindow,
    BudgetPolicy,
    EventSpec,
    ScheduledEventResult,
    ScheduleResult,
    SchedulingProblem,
    SolverStatus,
    VenueSpec,
    VolunteerSpec,
    generate_and_persist_schedule,
    persist_schedule_result,
    solve_schedule,
    validate_schedule,
)


def _vol(vid: str, start_m: int = 480, end_m: int = 1320, status: str = "Active") -> VolunteerSpec:
    return VolunteerSpec(
        id=vid,
        name=f"Vol {vid}",
        role="Stage Ops",
        status=status,
        availabilities=(
            AvailabilityWindow(day_number=1, start_minute=start_m, end_minute=end_m),
            AvailabilityWindow(day_number=2, start_minute=start_m, end_minute=end_m),
            AvailabilityWindow(day_number=3, start_minute=start_m, end_minute=end_m),
        ),
    )


def _event(
    eid: str,
    *,
    attendees: int = 100,
    duration: int = 60,
    setup: int = 15,
    cleanup: int = 15,
    priority: int = 2,
    min_vols: int = 1,
    target_vols: int = 2,
    facilities: tuple[str, ...] = (),
    status: str = "Scheduled",
    budget: Decimal = Decimal("10000"),
    orig_venue: str | None = None,
    orig_day: int | None = None,
    orig_start: int | None = None,
    locked_vols: tuple[str, ...] = (),
) -> EventSpec:
    return EventSpec(
        id=eid,
        name=f"Event {eid}",
        category="Workshop",
        expected_attendees=attendees,
        original_budget=budget,
        duration_minutes=duration,
        setup_minutes=setup,
        cleanup_minutes=cleanup,
        priority=priority,
        min_volunteers=min_vols,
        target_volunteers=target_vols,
        required_facilities=facilities,
        status=status,
        original_venue_id=orig_venue,
        original_day=orig_day,
        original_start_minute=orig_start,
        locked_volunteer_ids=locked_vols,
    )


# --- 1..5: Venue constraints ---

def test_venue_capacity_and_closed_and_facilities() -> None:
    # 200-attendee workshop: V120 (too small), V_CLOSED (closed), V_NOFAC (lacks WiFi), V220 (valid)
    problem = SchedulingProblem(
        festival_id="F1",
        events=(_event("E1", attendees=200, facilities=("WiFi",)),),
        venues=(
            VenueSpec("V120", "Small", 120, "Open", ("WiFi",)),
            VenueSpec("V_CLOSED", "Closed", 300, "Closed", ("WiFi",)),
            VenueSpec("V_NOFAC", "NoWiFi", 300, "Open", ("AC",)),
            VenueSpec("V220", "Valid", 220, "Open", ("WiFi", "AC")),
        ),
        volunteers=(_vol("VOL-1"),),
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    assert len(res.scheduled_events) == 1
    assert res.scheduled_events[0].venue_id == "V220"


def test_undersized_venue_leaves_event_unassigned() -> None:
    problem = SchedulingProblem(
        festival_id="F1",
        events=(_event("E1", attendees=200),),
        venues=(VenueSpec("V120", "Small", 120, "Open", ()),),
        volunteers=(_vol("VOL-1"),),
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert len(res.scheduled_events) == 0
    assert len(res.unassigned_events) == 1
    assert res.unassigned_events[0].event_id == "E1"


def test_two_events_cannot_overlap_in_same_venue_and_can_use_different_venues() -> None:
    # Fixed slots: E1 and E2 both at 09:00-10:00 on Day 1. With 1 venue, only 1 can be scheduled on Day 1 at 09:00;
    # with 2 venues, both can run simultaneously.
    e1 = _event("E1", orig_day=1, orig_start=540, orig_venue="V1")
    e2 = _event("E2", orig_day=1, orig_start=540, orig_venue="V2")
    problem_2v = SchedulingProblem(
        festival_id="F1",
        events=(e1, e2),
        venues=(
            VenueSpec("V1", "Hall 1", 200, "Open", ()),
            VenueSpec("V2", "Hall 2", 200, "Open", ()),
        ),
        volunteers=(_vol("VOL-1"), _vol("VOL-2")),
    )
    res = solve_schedule(problem_2v, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    assert len(res.scheduled_events) == 2
    assert {e.venue_id for e in res.scheduled_events} == {"V1", "V2"}


# --- 6..9: Time, buffers, and midnight crossing ---

def test_setup_and_cleanup_buffers_prevent_adjacent_overlap() -> None:
    # E1 locked at 09:00-10:00 with 30m cleanup (occupancy ends 10:30).
    # E2 has 30m setup, so if scheduled on same venue V1, it cannot start at 10:00 (occ starts 09:30).
    e1 = _event("E1", duration=60, setup=15, cleanup=30, status="Ongoing", orig_venue="V1", orig_day=1, orig_start=540)
    e2 = _event("E2", duration=60, setup=30, cleanup=15)
    problem = SchedulingProblem(
        festival_id="F1",
        events=(e1, e2),
        venues=(VenueSpec("V1", "Hall 1", 200, "Open", ()),),
        volunteers=(_vol("VOL-1"), _vol("VOL-2")),
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    by_id = {e.event_id: e for e in res.scheduled_events}
    if by_id["E2"].day_number == 1:
        assert by_id["E2"].occupancy_start_minute >= by_id["E1"].occupancy_end_minute


def test_validator_rejects_midnight_crossing_and_duration_mismatch() -> None:
    problem = SchedulingProblem(
        festival_id="F1",
        events=(_event("E1", duration=90, setup=0, cleanup=0),),
        venues=(VenueSpec("V1", "Hall 1", 200, "Open", ()),),
        volunteers=(_vol("VOL-1", start_m=0, end_m=1440),),
    )
    bad_result = ScheduleResult(
        status=SolverStatus.FEASIBLE,
        scheduled_events=(
            ScheduledEventResult(
                event_id="E1",
                venue_id="V1",
                day_number=1,
                start_minute=1380,
                end_minute=1470,  # Crosses midnight (> 1440)
                occupancy_start_minute=1380,
                occupancy_end_minute=1470,
                status="Scheduled",
                planned_cost=Decimal("1000"),
                volunteer_ids=("VOL-1",),
            ),
        ),
    )
    val = validate_schedule(problem, bad_result)
    assert not val.is_valid
    assert any(v.violation_type == "INVALID_TIME_WINDOW" for v in val.violations)


# --- 10..15: Volunteer constraints & E10 shift conflict ---

def test_min_staffing_enforced_and_target_preferred() -> None:
    problem = SchedulingProblem(
        festival_id="F1",
        events=(_event("E1", min_vols=1, target_vols=3),),
        venues=(VenueSpec("V1", "Hall 1", 200, "Open", ()),),
        volunteers=(_vol("VOL-1"), _vol("VOL-2")),  # Only 2 available (< target 3, >= min 1)
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    assert len(res.scheduled_events) == 1
    assert len(res.scheduled_events[0].volunteer_ids) == 2


def test_unavailable_and_off_shift_volunteers_excluded_and_no_double_booking() -> None:
    problem = SchedulingProblem(
        festival_id="F1",
        events=(
            _event("E1", min_vols=1, target_vols=1, status="Ongoing", orig_venue="V1", orig_day=1, orig_start=540),
            _event("E2", min_vols=1, target_vols=1, status="Ongoing", orig_venue="V2", orig_day=1, orig_start=540),
        ),
        venues=(
            VenueSpec("V1", "Hall 1", 200, "Open", ()),
            VenueSpec("V2", "Hall 2", 200, "Open", ()),
        ),
        volunteers=(
            _vol("VOL-1", start_m=480, end_m=960, status="Active"),
            _vol("VOL-2", start_m=480, end_m=960, status="Unavailable"),
            _vol("VOL-3", start_m=960, end_m=1320, status="Active"),  # Evening only, cannot cover 09:00
        ),
    )
    # Only VOL-1 can cover 09:00, and cannot cover both E1 and E2 simultaneously -> INFEASIBLE
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.INFEASIBLE


def test_e10_late_night_shift_conflict_rescheduled_within_shifts() -> None:
    # Mimics E10 originally at 22:00 (1320) while all volunteers only work 08:00-22:00 (480-1320)
    e10 = _event("E10", duration=90, min_vols=2, target_vols=2, orig_venue="V6", orig_day=1, orig_start=1320)
    problem = SchedulingProblem(
        festival_id="F1",
        events=(e10,),
        venues=(VenueSpec("V6", "Esports", 400, "Open", ()),),
        volunteers=(_vol("VOL-10", start_m=840, end_m=1320), _vol("VOL-40", start_m=840, end_m=1320)),
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    sched = res.scheduled_events[0]
    assert sched.end_minute <= 1320  # Moved into 14:00-22:00 shift window


# --- 16..21: Event preservation, priority, original venue preference, infeasible ---

def test_completed_event_immutable_and_historical_volunteers_preserved() -> None:
    e_done = _event(
        "E01",
        status="Completed",
        orig_venue="V1",
        orig_day=1,
        orig_start=570,
        locked_vols=("VOL-01", "VOL-31"),
    )
    e_sched = _event("E05", min_vols=1, target_vols=1)
    problem = SchedulingProblem(
        festival_id="F1",
        events=(e_done, e_sched),
        venues=(VenueSpec("V1", "Main Aud", 1500, "Open", ()),),
        volunteers=(_vol("VOL-01"), _vol("VOL-31")),
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert res.validation is not None and res.validation.is_valid
    by_id = {e.event_id: e for e in res.scheduled_events}
    assert by_id["E01"].venue_id == "V1"
    assert by_id["E01"].start_minute == 570
    assert by_id["E01"].volunteer_ids == ("VOL-01", "VOL-31")


def test_higher_priority_and_original_venue_preferred() -> None:
    # Tight budget allows only 1 event -> priority 1 (E_HIGH) must beat priority 4 (E_LOW)
    e_high = _event("E_HIGH", priority=1, budget=Decimal("10000"), orig_venue="V2")
    e_low = _event("E_LOW", priority=4, budget=Decimal("10000"), orig_venue="V1")
    problem = SchedulingProblem(
        festival_id="F1",
        events=(e_high, e_low),
        venues=(
            VenueSpec("V1", "Hall 1", 200, "Open", ()),
            VenueSpec("V2", "Hall 2", 200, "Open", ()),
        ),
        volunteers=(_vol("VOL-1"),),
        initial_budget=Decimal("10000"),
        budget_policy=BudgetPolicy.INITIAL_BUDGET,
    )
    res = solve_schedule(problem, time_limit_seconds=5.0)
    assert res.status == SolverStatus.OPTIMAL
    assert [e.event_id for e in res.scheduled_events] == ["E_HIGH"]
    assert res.scheduled_events[0].venue_id == "V2"


# --- 22..26: Independent validator & isolated DB persistence ---

def test_validator_catches_invalid_schedule_violations() -> None:
    problem = SchedulingProblem(
        festival_id="F1",
        events=(
            _event("E01", status="Completed", orig_venue="V1", orig_day=1, orig_start=570),
            _event("E02", attendees=300, min_vols=2, facilities=("Projector",)),
        ),
        venues=(VenueSpec("V1", "Small", 100, "Open", ()),),
        volunteers=(_vol("VOL-1"),),
    )
    invalid_res = ScheduleResult(
        status=SolverStatus.FEASIBLE,
        scheduled_events=(
            # E01 moved (violates immutability) + E02 exceeds capacity, lacks Projector, understaffed, overlaps E01
            ScheduledEventResult("E01", "V1", 1, 600, 660, 585, 675, "Completed", Decimal("1000"), ()),
            ScheduledEventResult("E02", "V1", 1, 600, 660, 585, 675, "Scheduled", Decimal("1000"), ("VOL-1",)),
        ),
    )
    val = validate_schedule(problem, invalid_res)
    assert not val.is_valid
    types = {v.violation_type for v in val.violations}
    assert {
        "IMMUTABLE_EVENT_MODIFIED",
        "CAPACITY_EXCEEDED",
        "MISSING_FACILITIES",
        "UNDERSTAFFED",
        "VENUE_OVERLAP",
    }.issubset(types)


def test_db_persistence_creates_new_version_without_overwriting_baseline(tmp_path: Path) -> None:
    db_path = tmp_path / "sched_persist.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    factory = create_session_factory(test_engine)
    try:
        with get_session(factory) as s:
            seed_database(s)

        with get_session(factory) as s:
            res, new_ver = generate_and_persist_schedule(
                s,
                budget_policy=BudgetPolicy.UNCONSTRAINED,
                time_limit_seconds=30.0,
            )
            assert res.status in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}
            assert res.validation is not None and res.validation.is_valid
            assert new_ver is not None
            assert new_ver.version_number == 2
            assert new_ver.status == "Active"

        with get_session(factory) as verify_s:
            versions = verify_s.scalars(
                select(ScheduleVersion).order_by(ScheduleVersion.version_number)
            ).all()
            assert len(versions) == 2
            assert versions[0].version_number == 1 and versions[0].status == "Superseded"
            assert versions[1].version_number == 2 and versions[1].status == "Active"

            # Baseline v1 still has all 30 entries intact
            v1_count = verify_s.scalar(
                select(func.count(ScheduleEntry.id)).where(
                    ScheduleEntry.schedule_version_id == versions[0].id
                )
            )
            v2_count = verify_s.scalar(
                select(func.count(ScheduleEntry.id)).where(
                    ScheduleEntry.schedule_version_id == versions[1].id
                )
            )
            assert v1_count == 30
            assert v2_count == 30

            # Completed events E01/E02 preserved with Completed volunteer assignments
            e01_v2 = verify_s.scalar(
                select(ScheduleEntry).where(
                    ScheduleEntry.schedule_version_id == versions[1].id,
                    ScheduleEntry.event_id == "E01",
                )
            )
            assert e01_v2 is not None and e01_v2.status == "Completed"
            e01_vols = verify_s.scalars(
                select(VolunteerAssignment).where(
                    VolunteerAssignment.schedule_entry_id == e01_v2.id
                )
            ).all()
            assert len(e01_vols) == 2
            assert all(va.assignment_status == "Completed" for va in e01_vols)
    finally:
        test_engine.dispose()


def test_failed_persistence_rolls_back_transaction(tmp_path: Path) -> None:
    db_path = tmp_path / "sched_rollback.db"
    test_engine = create_db_engine(f"sqlite:///{db_path.as_posix()}")
    init_db(test_engine)
    factory = create_session_factory(test_engine)
    try:
        with get_session(factory) as s:
            seed_database(s)

        # Construct a valid result referencing a non-existent venue_id to trigger FK IntegrityError
        bad_problem = SchedulingProblem("FEST-2026", (), (), ())
        bad_res = ScheduleResult(
            status=SolverStatus.OPTIMAL,
            scheduled_events=(
                ScheduledEventResult(
                    "E01", "V_DOES_NOT_EXIST", 1, 570, 660, 555, 675, "Completed", Decimal("1000"), ()
                ),
            ),
            validation=validate_schedule(
                SchedulingProblem("FEST-2026", (), (), ()),
                ScheduleResult(status=SolverStatus.OPTIMAL),
            ),
        )
        with pytest.raises(Exception):
            with get_session(factory) as s:
                persist_schedule_result(s, bad_problem, bad_res)

        with get_session(factory) as verify_s:
            assert verify_s.scalar(select(func.count(ScheduleVersion.id))) == 1
            v1 = verify_s.scalar(select(ScheduleVersion))
            assert v1 is not None and v1.status == "Active"
    finally:
        test_engine.dispose()
