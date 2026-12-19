"""Read-only volunteer endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import VolunteerResponse
from app.services.read_service import get_volunteer_by_id, list_volunteers

router = APIRouter(prefix="/volunteers", tags=["Volunteers"])


@router.get("", response_model=list[VolunteerResponse])
def read_volunteers(db: Session = Depends(get_db)) -> list[VolunteerResponse]:
    """Return all volunteers (without exposing personal phone numbers)."""
    return list_volunteers(db)


@router.get("/{volunteer_id}", response_model=VolunteerResponse)
def read_volunteer(volunteer_id: str, db: Session = Depends(get_db)) -> VolunteerResponse:
    """Return a single volunteer by ID."""
    volunteer = get_volunteer_by_id(db, volunteer_id)
    if volunteer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Volunteer '{volunteer_id}' not found.",
        )
    return volunteer
