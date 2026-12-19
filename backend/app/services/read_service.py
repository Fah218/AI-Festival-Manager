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
)
from app.schemas import EventResponse, FestivalResponse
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


def _active_entries_by_event(db: Session) -> dict[str, ScheduleEntry]:
    active_version_id = db.scalar(
        select(ScheduleVersion.id)
        .where(ScheduleVersion.status == "Active")
        .order_by(ScheduleVersion.version_number.desc())
        .limit(1)
    )
    if active_version_id is None:
        return {}
    entries = db.scalars(
        select(ScheduleEntry).where(ScheduleEntry.schedule_version_id == active_version_id)
    ).all()
    return {entry.event_id: entry for entry in entries}


def _to_event_response(event: Event, entry: ScheduleEntry | None) -> EventResponse:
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
    results = [_to_event_response(e, entry_map.get(e.id)) for e in events]
    if status is not None:
        results = [r for r in results if r.status == status]
    return results


def get_event_by_id(db: Session, event_id: str) -> EventResponse | None:
    """Fetch a single event by ID with its active schedule entry fields if present."""
    event = db.get(Event, event_id)
    if event is None:
        return None
    entry_map = _active_entries_by_event(db)
    return _to_event_response(event, entry_map.get(event.id))


def list_venues(db: Session) -> list[Venue]:
    return list(db.scalars(select(Venue).order_by(Venue.id)).all())


def get_venue_by_id(db: Session, venue_id: str) -> Venue | None:
    return db.get(Venue, venue_id)


def list_volunteers(db: Session) -> list[Volunteer]:
    return list(db.scalars(select(Volunteer).order_by(Volunteer.id)).all())


def get_volunteer_by_id(db: Session, volunteer_id: str) -> Volunteer | None:
    return db.get(Volunteer, volunteer_id)


def list_budget_categories(db: Session) -> list[BudgetCategory]:
    return list(db.scalars(select(BudgetCategory).order_by(BudgetCategory.id)).all())


def list_sponsors(db: Session) -> list[Sponsor]:
    return list(db.scalars(select(Sponsor).order_by(Sponsor.id)).all())
