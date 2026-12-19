"""Festival metadata endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import FestivalResponse
from app.services.read_service import get_festival_overview

router = APIRouter(tags=["Festival"])


@router.get("/festival", response_model=FestivalResponse)
def read_festival(db: Session = Depends(get_db)) -> FestivalResponse:
    """Return festival metadata and live entity counts from the database."""
    festival = get_festival_overview(db)
    if festival is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Festival record not found.",
        )
    return festival
