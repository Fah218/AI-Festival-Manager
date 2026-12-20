"""Read-only event endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import EventResponse, EventStatusUpdateRequest, EventStatusUpdateResponse
from app.services.event_service import EventTransitionError, update_event_status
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


@router.patch("/{event_id}/status", response_model=EventStatusUpdateResponse)
def patch_event_status(
    event_id: str,
    payload: EventStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> EventStatusUpdateResponse:
    """Apply an allowed backend-validated event lifecycle status transition."""
    try:
        return update_event_status(
            db,
            event_id,
            payload.status,
            reason=payload.reason,
        )
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except EventTransitionError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
