"""Read-only venue endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import VenueResponse
from app.services.read_service import get_venue_by_id, list_venues

router = APIRouter(prefix="/venues", tags=["Venues"])


@router.get("", response_model=list[VenueResponse])
def read_venues(db: Session = Depends(get_db)) -> list[VenueResponse]:
    """Return all venues."""
    return list_venues(db)


@router.get("/{venue_id}", response_model=VenueResponse)
def read_venue(venue_id: str, db: Session = Depends(get_db)) -> VenueResponse:
    """Return a single venue by its ID."""
    venue = get_venue_by_id(db, venue_id)
    if venue is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Venue '{venue_id}' not found.",
        )
    return venue
