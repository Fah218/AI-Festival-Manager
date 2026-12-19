"""Read-only event endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import EventResponse
from app.services.read_service import get_event_by_id, list_events

router = APIRouter(prefix="/events", tags=["Events"])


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
