"""Read-only database query service for Festival.AI."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    BudgetCategory,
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
from app.schemas import (
    EventResponse,
    EventVolunteerAssignmentResponse,
    FestivalResponse,
    VolunteerAvailabilityResponse,
    VolunteerEventAssignmentResponse,
    VolunteerResponse,
)
from app.services.crisis_service import compute_current_budget


def get_festival_overview(db: Session) -> FestivalResponse | None:
    """Fetch the festival record along with live DB entity counts."""
    festival = db.scalar(select(Festival).order_by(Festival.id))
    if festival is None:
        return None

    venue_count = db.scalar(
        select(func.count(Venue.id)).where(Venue.festival_id == festival.id)
    ) or 0
    event_count = db.scalar(
        select(func.count(Event.id)).where(Event.festival_id == festival.id)
    ) or 0
    volunteer_count = db.scalar(
        select(func.count(Volunteer.id)).where(Volunteer.festival_id == festival.id)
    ) or 0

    return FestivalResponse(
        id=festival.id,
        name=festival.name,
        edition=festival.edition,
        start_date=festival.start_date,
        end_date=festival.end_date,
        total_attendees=festival.total_attendees,
        initial_budget=festival.initial_budget,
        current_available_budget=compute_current_budget(db, festival),
        currency=festival.currency,
        venue_count=venue_count,
        event_count=event_count,
        volunteer_count=volunteer_count,
    )


def _active_version_id(db: Session) -> int | None:
    return db.scalar(
        select(ScheduleVersion.id)
        .where(ScheduleVersion.status == "Active")
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )


def _active_entries_by_event(db: Session) -> dict[str, ScheduleEntry]:
    active_version_id = _active_version_id(db)
    if active_version_id is None:
        return {}
    entries = db.scalars(
        select(ScheduleEntry).where(ScheduleEntry.schedule_version_id == active_version_id)
    ).all()
    return {entry.event_id: entry for entry in entries}


def _active_assignments_by_event(
    db: Session,
    *,
    event_id: str | None = None,
) -> dict[str, list[EventVolunteerAssignmentResponse]]:
    active_version_id = _active_version_id(db)
    if active_version_id is None:
        return {}
    stmt = (
        select(
            ScheduleEntry.event_id,
            Volunteer.id,
            Volunteer.name,
            VolunteerAssignment.assigned_role,
            VolunteerAssignment.assignment_status,
        )
        .join(VolunteerAssignment, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
        .join(Volunteer, Volunteer.id == VolunteerAssignment.volunteer_id)
        .where(ScheduleEntry.schedule_version_id == active_version_id)
        .order_by(Volunteer.id)
    )
    if event_id is not None:
        stmt = stmt.where(ScheduleEntry.event_id == event_id)
    rows = db.execute(stmt).all()
    grouped: dict[str, list[EventVolunteerAssignmentResponse]] = {}
    for ev_id, vol_id, vol_name, role, assign_status in rows:
        grouped.setdefault(ev_id, []).append(
            EventVolunteerAssignmentResponse(
                volunteer_id=vol_id,
                volunteer_name=vol_name,
                assigned_role=role,
                assignment_status=assign_status,
            )
        )
    return grouped


def _to_event_response(
    event: Event,
    entry: ScheduleEntry | None,
    assignments: list[EventVolunteerAssignmentResponse] | None = None,
) -> EventResponse:
    assigned_list = assignments or []
    active_count = sum(1 for a in assigned_list if a.assignment_status != "Cancelled")
    return EventResponse(
        id=event.id,
        festival_id=event.festival_id,
        name=event.name,
        category=event.category,
        speaker=event.speaker,
        expected_attendees=event.expected_attendees,
        original_budget=event.original_budget,
        duration_minutes=event.duration_minutes,
        setup_minutes=event.setup_minutes,
        cleanup_minutes=event.cleanup_minutes,
        priority=event.priority,
        target_volunteers=event.target_volunteers,
        min_volunteers=event.min_volunteers,
        required_facilities=list(event.required_facilities),
        status=entry.status if entry else None,
        venue_id=entry.venue_id if entry else None,
        day_number=entry.day_number if entry else None,
        start_time=entry.start_time if entry else None,
        end_time=entry.end_time if entry else None,
        assigned_volunteers=assigned_list,
        assigned_volunteer_count=active_count,
    )


def list_events(
    db: Session,
    *,
    status: str | None = None,
    category: str | None = None,
) -> list[EventResponse]:
    """List events with optional category and active-schedule status filters."""
    stmt = select(Event).order_by(Event.id)
    if category is not None:
        stmt = stmt.where(Event.category == category)
    events = db.scalars(stmt).all()

    entry_map = _active_entries_by_event(db)
    assign_map = _active_assignments_by_event(db)
    results = [_to_event_response(e, entry_map.get(e.id), assign_map.get(e.id)) for e in events]
    if status is not None:
        results = [r for r in results if r.status == status]
    return results


def get_event_by_id(db: Session, event_id: str) -> EventResponse | None:
    """Fetch a single event by ID with its active schedule entry fields if present."""
    event = db.get(Event, event_id)
    if event is None:
        return None
    entry_map = _active_entries_by_event(db)
    assign_map = _active_assignments_by_event(db, event_id=event_id)
    return _to_event_response(event, entry_map.get(event.id), assign_map.get(event.id))


def list_venues(db: Session) -> list[Venue]:
    return list(db.scalars(select(Venue).order_by(Venue.id)).all())


def get_venue_by_id(db: Session, venue_id: str) -> Venue | None:
    return db.get(Venue, venue_id)


def _active_assignments_by_volunteer(
    db: Session,
    *,
    volunteer_id: str | None = None,
) -> dict[str, list[VolunteerEventAssignmentResponse]]:
    active_version_id = _active_version_id(db)
    if active_version_id is None:
        return {}
    stmt = (
        select(
            VolunteerAssignment.volunteer_id,
            Event.id,
            Event.name,
            ScheduleEntry.day_number,
            ScheduleEntry.start_time,
            ScheduleEntry.end_time,
            ScheduleEntry.venue_id,
            VolunteerAssignment.assigned_role,
            VolunteerAssignment.assignment_status,
        )
        .join(ScheduleEntry, VolunteerAssignment.schedule_entry_id == ScheduleEntry.id)
        .join(Event, Event.id == ScheduleEntry.event_id)
        .where(ScheduleEntry.schedule_version_id == active_version_id)
        .order_by(ScheduleEntry.day_number, ScheduleEntry.start_time, Event.id)
    )
    if volunteer_id is not None:
        stmt = stmt.where(VolunteerAssignment.volunteer_id == volunteer_id)
    rows = db.execute(stmt).all()
    grouped: dict[str, list[VolunteerEventAssignmentResponse]] = {}
    for vol_id, ev_id, ev_name, day_num, start_t, end_t, venue_id, role, assign_status in rows:
        grouped.setdefault(vol_id, []).append(
            VolunteerEventAssignmentResponse(
                event_id=ev_id,
                event_name=ev_name,
                day_number=day_num,
                start_time=start_t,
                end_time=end_t,
                venue_id=venue_id,
                assigned_role=role,
                assignment_status=assign_status,
            )
        )
    return grouped


def _availabilities_by_volunteer(
    db: Session,
    *,
    volunteer_id: str | None = None,
) -> dict[str, list[VolunteerAvailabilityResponse]]:
    stmt = select(VolunteerAvailability).order_by(
        VolunteerAvailability.day_number, VolunteerAvailability.start_time
    )
    if volunteer_id is not None:
        stmt = stmt.where(VolunteerAvailability.volunteer_id == volunteer_id)
    rows = db.scalars(stmt).all()
    grouped: dict[str, list[VolunteerAvailabilityResponse]] = {}
    for av in rows:
        grouped.setdefault(av.volunteer_id, []).append(
            VolunteerAvailabilityResponse(
                day_number=av.day_number,
                start_time=av.start_time,
                end_time=av.end_time,
                availability_status=av.availability_status,
            )
        )
    return grouped


def _to_volunteer_response(
    volunteer: Volunteer,
    assignments: list[VolunteerEventAssignmentResponse] | None = None,
    availabilities: list[VolunteerAvailabilityResponse] | None = None,
) -> VolunteerResponse:
    return VolunteerResponse(
        id=volunteer.id,
        festival_id=volunteer.festival_id,
        name=volunteer.name,
        role=volunteer.role,
        skills=list(volunteer.skills),
        status=volunteer.status,
        assigned_events=assignments or [],
        availabilities=availabilities or [],
    )


def list_volunteers(db: Session) -> list[VolunteerResponse]:
    volunteers = db.scalars(select(Volunteer).order_by(Volunteer.id)).all()
    assign_map = _active_assignments_by_volunteer(db)
    avail_map = _availabilities_by_volunteer(db)
    return [
        _to_volunteer_response(v, assign_map.get(v.id), avail_map.get(v.id))
        for v in volunteers
    ]


def get_volunteer_by_id(db: Session, volunteer_id: str) -> VolunteerResponse | None:
    volunteer = db.get(Volunteer, volunteer_id)
    if volunteer is None:
        return None
    assign_map = _active_assignments_by_volunteer(db, volunteer_id=volunteer_id)
    avail_map = _availabilities_by_volunteer(db, volunteer_id=volunteer_id)
    return _to_volunteer_response(volunteer, assign_map.get(volunteer.id), avail_map.get(volunteer.id))


def list_budget_categories(db: Session) -> list[BudgetCategory]:
    return list(db.scalars(select(BudgetCategory).order_by(BudgetCategory.id)).all())


def list_sponsors(db: Session) -> list[Sponsor]:
    return list(db.scalars(select(Sponsor).order_by(Sponsor.id)).all())
