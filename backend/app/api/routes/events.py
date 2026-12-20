"""Read-only event endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.change_log import ChangeLog
from app.models.festival import Festival
from app.models.schedule import ScheduleEntry, ScheduleVersion
from app.schemas import EventResponse
from app.services.read_service import get_event_by_id, list_events

router = APIRouter(prefix="/events", tags=["Events"])


class EventStatusUpdateRequest(BaseModel):
    status: str


@router.get("", response_model=list[EventResponse])
def read_events(
    event_status: str | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[EventResponse]:
    """Return festival events, optionally filtered by status or category."""
    return list_events(db, status=event_status, category=category)


@router.get("/{event_id}", response_model=EventResponse)
def read_event(event_id: str, db: Session = Depends(get_db)) -> EventResponse:
    """Return a single event by its ID."""
    event = get_event_by_id(db, event_id)
    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event '{event_id}' not found.",
        )
    return event


@router.patch("/{event_id}/status", response_model=EventResponse)
def update_event_status(
    event_id: str,
    payload: EventStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> EventResponse:
    """Update an event's status in the active schedule and record a ChangeLog entry."""
    valid_statuses = {"Scheduled", "Ongoing", "Completed", "Cancelled", "Rescheduled"}
    if payload.status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{payload.status}'.",
        )

    entry = db.scalar(
        select(ScheduleEntry)
        .where(ScheduleEntry.event_id == event_id)
        .order_by(ScheduleEntry.id.desc())
    )
    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Event '{event_id}' not found in active schedule.",
        )
    if entry.status == "Completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Event '{event_id}' is already Completed and locked.",
        )

    old_status = entry.status
    entry.status = payload.status

    festival = db.scalar(select(Festival))
    version = db.scalar(select(ScheduleVersion).order_by(ScheduleVersion.id.desc()))
    if festival is not None:
        db.add(
            ChangeLog(
                festival_id=festival.id,
                schedule_version_id=version.id if version else None,
                event_id=event_id,
                change_type="ManualStatusUpdate",
                reason=f"Updated {event_id} status: {old_status} -> {payload.status}",
            )
        )

    db.commit()
    updated = get_event_by_id(db, event_id)
    assert updated is not None
    return updated
