"""Backend-controlled event lifecycle status transition service."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    ChangeLog,
    Event,
    ScheduleEntry,
    ScheduleVersion,
    VolunteerAssignment,
)
from app.schemas import EventResponse, EventStatusUpdateResponse
from app.services.crisis_service import compute_current_budget
from app.services.read_service import get_event_by_id
from app.services.scheduler import (
    BudgetPolicy,
    ScheduledEventResult,
    ScheduleResult,
    SolverStatus,
    load_problem_from_db,
    validate_schedule,
)

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "Scheduled": {"Ongoing", "Cancelled"},
    "Ongoing": {"Completed"},
}


class EventTransitionError(ValueError):
    """Raised when an event status transition is invalid or violates constraints."""


def update_event_status(
    session: Session,
    event_id: str,
    target_status: str,
    *,
    reason: str | None = None,
) -> EventStatusUpdateResponse:
    """
    Validate and apply an allowed event status transition atomically.

    Allowed transitions:
    - Scheduled -> Ongoing
    - Ongoing -> Completed
    - Scheduled -> Cancelled
    """
    event_obj = session.get(Event, event_id)
    if event_obj is None:
        raise LookupError(f"Event '{event_id}' not found.")

    active_version = session.scalar(
        select(ScheduleVersion)
        .where(
            ScheduleVersion.festival_id == event_obj.festival_id,
            ScheduleVersion.status == "Active",
        )
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )
    if active_version is None:
        raise EventTransitionError("No active schedule version exists.")

    entry = session.scalar(
        select(ScheduleEntry).where(
            ScheduleEntry.schedule_version_id == active_version.id,
            ScheduleEntry.event_id == event_id,
        )
    )
    if entry is None:
        raise EventTransitionError(f"Event '{event_id}' has no entry in active schedule v{active_version.version_number}.")

    current_status = entry.status
    if current_status == "Completed":
        raise EventTransitionError(f"Completed event '{event_id}' is immutable and cannot be modified.")

    allowed = ALLOWED_TRANSITIONS.get(current_status, set())
    if target_status not in allowed:
        raise EventTransitionError(
            f"Invalid status transition for '{event_id}': '{current_status}' -> '{target_status}'."
        )

    prev_state = {
        "status": current_status,
        "venue_id": entry.venue_id,
        "day_number": entry.day_number,
        "planned_cost": str(entry.planned_cost),
    }

    if target_status == "Ongoing":
        entry.status = "Ongoing"
        change_type = "EventStatusUpdated"
        log_reason = reason or f"Marked {event_id} ({event_obj.name}) as Ongoing."
        msg = f"{event_id} transitioned from Scheduled to Ongoing."

    elif target_status == "Completed":
        entry.status = "Completed"
        assignments = session.scalars(
            select(VolunteerAssignment).where(VolunteerAssignment.schedule_entry_id == entry.id)
        ).all()
        for va in assignments:
            va.assignment_status = "Completed"
        change_type = "Completed"
        log_reason = reason or f"Marked {event_id} ({event_obj.name}) as Completed and locked history."
        msg = f"{event_id} marked Completed and locked."

    elif target_status == "Cancelled":
        entry.status = "Cancelled"
        entry.venue_id = None
        entry.day_number = None
        entry.start_time = None
        entry.end_time = None
        entry.planned_cost = Decimal("0.00")
        entry.cancellation_reason = reason or "Cancelled via Event Management"

        assignments = session.scalars(
            select(VolunteerAssignment).where(VolunteerAssignment.schedule_entry_id == entry.id)
        ).all()
        for va in assignments:
            va.assignment_status = "Cancelled"

        session.flush()

        # Independently validate remaining active schedule entries
        current_budget = compute_current_budget(session, event_obj.festival)
        problem = load_problem_from_db(
            session,
            festival_id=event_obj.festival_id,
            budget_policy=BudgetPolicy.INITIAL_BUDGET,
            budget_override=current_budget,
        )
        remaining_entries = session.scalars(
            select(ScheduleEntry).where(
                ScheduleEntry.schedule_version_id == active_version.id,
                ScheduleEntry.status != "Cancelled",
            )
        ).all()
        events_by_id = {e.id: e for e in problem.events}
        sched_items: list[ScheduledEventResult] = []
        for rem in remaining_entries:
            ev_spec = events_by_id[rem.event_id]
            s_min = rem.start_time.hour * 60 + rem.start_time.minute if rem.start_time else 0
            e_min = rem.end_time.hour * 60 + rem.end_time.minute if rem.end_time else 0
            vols = tuple(
                va.volunteer_id
                for va in session.scalars(
                    select(VolunteerAssignment).where(VolunteerAssignment.schedule_entry_id == rem.id)
                ).all()
            )
            sched_items.append(
                ScheduledEventResult(
                    event_id=rem.event_id,
                    venue_id=rem.venue_id or "",
                    day_number=rem.day_number or 1,
                    start_minute=s_min,
                    end_minute=e_min,
                    occupancy_start_minute=s_min - ev_spec.setup_minutes,
                    occupancy_end_minute=e_min + ev_spec.cleanup_minutes,
                    status=rem.status,
                    planned_cost=rem.planned_cost,
                    volunteer_ids=vols,
                )
            )
        validation = validate_schedule(
            problem,
            ScheduleResult(status=SolverStatus.OPTIMAL, scheduled_events=tuple(sched_items)),
        )
        if not validation.is_valid:
            session.rollback()
            raise EventTransitionError(
                f"Cancelling '{event_id}' failed schedule validation: {validation.violations[0].explanation}"
            )

        change_type = "EventCancelled"
        log_reason = entry.cancellation_reason
        msg = f"{event_id} cancelled; venue and volunteer allocations released."

    session.add(
        ChangeLog(
            festival_id=event_obj.festival_id,
            schedule_version_id=active_version.id,
            event_id=event_id,
            change_type=change_type,
            previous_state=prev_state,
            new_state={
                "status": entry.status,
                "venue_id": entry.venue_id,
                "planned_cost": str(entry.planned_cost),
            },
            reason=log_reason,
        )
    )
    session.commit()

    updated_event: EventResponse | None = get_event_by_id(session, event_id)
    assert updated_event is not None
    return EventStatusUpdateResponse(event=updated_event, message=msg)
