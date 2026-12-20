"""Database loader and transactional schedule persistence for Step 6."""

from __future__ import annotations

from datetime import time
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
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

from .cpsat_solver import solve_schedule
from .types import (
    AvailabilityWindow,
    BudgetPolicy,
    EventSpec,
    ScheduleResult,
    SchedulingProblem,
    SolverStatus,
    VenueSpec,
    VolunteerSpec,
)


def _time_to_minutes(t: time | None) -> int | None:
    if t is None:
        return None
    return t.hour * 60 + t.minute


def _minutes_to_time(m: int) -> time:
    return time(hour=m // 60, minute=m % 60)


def load_problem_from_db(
    session: Session,
    *,
    festival_id: str | None = None,
    budget_policy: BudgetPolicy = BudgetPolicy.INITIAL_BUDGET,
    budget_override: Decimal | None = None,
) -> SchedulingProblem:
    """Load festival, venues, events, volunteers, and baseline locks from SQLite."""
    fest = (
        session.get(Festival, festival_id)
        if festival_id
        else session.scalar(select(Festival).order_by(Festival.id))
    )
    if fest is None:
        raise ValueError("Festival record not found in database.")

    venues = session.scalars(
        select(Venue).where(Venue.festival_id == fest.id).order_by(Venue.id)
    ).all()
    events = session.scalars(
        select(Event).where(Event.festival_id == fest.id).order_by(Event.id)
    ).all()
    volunteers = session.scalars(
        select(Volunteer).where(Volunteer.festival_id == fest.id).order_by(Volunteer.id)
    ).all()

    avails_by_vol: dict[str, list[AvailabilityWindow]] = {}
    avail_rows = session.scalars(select(VolunteerAvailability)).all()
    for av in avail_rows:
        if av.availability_status == "Unavailable":
            continue
        avails_by_vol.setdefault(av.volunteer_id, []).append(
            AvailabilityWindow(
                day_number=av.day_number,
                start_minute=av.start_time.hour * 60 + av.start_time.minute,
                end_minute=av.end_time.hour * 60 + av.end_time.minute,
            )
        )

    active_version = session.scalar(
        select(ScheduleVersion)
        .where(ScheduleVersion.festival_id == fest.id, ScheduleVersion.status == "Active")
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )

    entries_by_event: dict[str, ScheduleEntry] = {}
    locked_vols_by_event: dict[str, list[str]] = {}
    if active_version is not None:
        entry_rows = session.scalars(
            select(ScheduleEntry).where(ScheduleEntry.schedule_version_id == active_version.id)
        ).all()
        for entry in entry_rows:
            entries_by_event[entry.event_id] = entry
        assign_rows = session.execute(
            select(ScheduleEntry.event_id, VolunteerAssignment.volunteer_id)
            .join(VolunteerAssignment, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
            .where(
                ScheduleEntry.schedule_version_id == active_version.id,
                VolunteerAssignment.assignment_status != "Cancelled",
            )
        ).all()
        for eid, vid in assign_rows:
            locked_vols_by_event.setdefault(eid, []).append(vid)

    confirmed_sponsors = session.scalar(
        select(func.coalesce(func.sum(Sponsor.contribution), 0)).where(
            Sponsor.festival_id == fest.id,
            Sponsor.status == "Confirmed",
        )
    )

    event_specs = tuple(
        EventSpec(
            id=e.id,
            name=e.name,
            category=e.category,
            expected_attendees=e.expected_attendees,
            original_budget=e.original_budget,
            duration_minutes=e.duration_minutes or 90,
            setup_minutes=e.setup_minutes,
            cleanup_minutes=e.cleanup_minutes,
            priority=e.priority or 3,
            min_volunteers=e.min_volunteers if e.min_volunteers is not None else 1,
            target_volunteers=e.target_volunteers,
            required_facilities=tuple(e.required_facilities or ()),
            status=entries_by_event[e.id].status if e.id in entries_by_event else "Scheduled",
            original_venue_id=entries_by_event[e.id].venue_id if e.id in entries_by_event else None,
            original_day=entries_by_event[e.id].day_number if e.id in entries_by_event else None,
            original_start_minute=(
                _time_to_minutes(entries_by_event[e.id].start_time)
                if e.id in entries_by_event
                else None
            ),
            locked_volunteer_ids=tuple(sorted(locked_vols_by_event.get(e.id, []))),
        )
        for e in events
    )

    venue_specs = tuple(
        VenueSpec(
            id=v.id,
            name=v.name,
            capacity=v.capacity,
            status=v.status,
            facilities=tuple(v.facilities or ()),
        )
        for v in venues
    )

    volunteer_specs = tuple(
        VolunteerSpec(
            id=vol.id,
            name=vol.name,
            role=vol.role,
            status=vol.status,
            availabilities=tuple(avails_by_vol.get(vol.id, [])),
        )
        for vol in volunteers
    )

    return SchedulingProblem(
        festival_id=fest.id,
        events=event_specs,
        venues=venue_specs,
        volunteers=volunteer_specs,
        initial_budget=budget_override if budget_override is not None else fest.initial_budget,
        confirmed_sponsor_total=Decimal(str(confirmed_sponsors or 0)),
        budget_policy=budget_policy,
    )


def persist_schedule_result(
    session: Session,
    problem: SchedulingProblem,
    result: ScheduleResult,
    *,
    change_summary: str = "Initial CP-SAT optimized schedule",
    commit: bool = True,
) -> ScheduleVersion:
    """Persist a validated ScheduleResult as a new ScheduleVersion without mutating history."""
    if result.status not in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}:
        raise ValueError(f"Cannot persist non-feasible solver status: {result.status.value}")
    if result.validation is None or not result.validation.is_valid:
        raise ValueError("Cannot persist schedule that failed independent validation.")

    prev_active = session.scalar(
        select(ScheduleVersion)
        .where(
            ScheduleVersion.festival_id == problem.festival_id,
            ScheduleVersion.status == "Active",
        )
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )
    max_ver = (
        session.scalar(
            select(func.coalesce(func.max(ScheduleVersion.version_number), 0)).where(
                ScheduleVersion.festival_id == problem.festival_id
            )
        )
        or 0
    )

    if prev_active is not None:
        prev_active.status = "Superseded"

    new_version = ScheduleVersion(
        festival_id=problem.festival_id,
        version_number=max_ver + 1,
        status="Active",
        parent_version_id=prev_active.id if prev_active else None,
        change_summary=change_summary,
    )
    session.add(new_version)
    session.flush()

    vols_by_id = {
        v.id: v
        for v in session.scalars(
            select(Volunteer).where(Volunteer.festival_id == problem.festival_id)
        ).all()
    }
    events_by_id = {e.id: e for e in problem.events}

    for entry_res in result.scheduled_events:
        db_entry = ScheduleEntry(
            schedule_version_id=new_version.id,
            event_id=entry_res.event_id,
            venue_id=entry_res.venue_id,
            day_number=entry_res.day_number,
            start_time=_minutes_to_time(entry_res.start_minute),
            end_time=_minutes_to_time(entry_res.end_minute),
            status=entry_res.status,
            planned_cost=entry_res.planned_cost,
        )
        session.add(db_entry)
        session.flush()

        assign_status = "Completed" if entry_res.status == "Completed" else "Assigned"
        for vol_id in entry_res.volunteer_ids:
            vol_obj = vols_by_id.get(vol_id)
            role = vol_obj.role if vol_obj else "General"
            session.add(
                VolunteerAssignment(
                    schedule_entry_id=db_entry.id,
                    volunteer_id=vol_id,
                    assigned_role=role,
                    assignment_status=assign_status,
                )
            )

    for un_info in result.unassigned_events:
        ev = events_by_id[un_info.event_id]
        session.add(
            ScheduleEntry(
                schedule_version_id=new_version.id,
                event_id=ev.id,
                venue_id=None,
                day_number=None,
                start_time=None,
                end_time=None,
                status="Cancelled",
                planned_cost=Decimal("0.00"),
                cancellation_reason=un_info.reason,
            )
        )

    if commit:
        session.commit()
    else:
        session.flush()
    return new_version


def generate_and_persist_schedule(
    session: Session,
    *,
    festival_id: str | None = None,
    budget_policy: BudgetPolicy = BudgetPolicy.INITIAL_BUDGET,
    time_limit_seconds: float = 30.0,
) -> tuple[ScheduleResult, ScheduleVersion | None]:
    """Load problem from DB, run CP-SAT solver + validator, and persist on success."""
    problem = load_problem_from_db(
        session,
        festival_id=festival_id,
        budget_policy=budget_policy,
    )
    result = solve_schedule(problem, time_limit_seconds=time_limit_seconds)
    if (
        result.status in {SolverStatus.OPTIMAL, SolverStatus.FEASIBLE}
        and result.validation is not None
        and result.validation.is_valid
    ):
        version = persist_schedule_result(
            session,
            problem,
            result,
            change_summary=result.diagnostics,
        )
        return result, version
    return result, None
