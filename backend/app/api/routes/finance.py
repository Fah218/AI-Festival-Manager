"""Read-only budget and sponsor endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas import BudgetCategoryResponse, SponsorResponse
from app.services.read_service import list_budget_categories, list_sponsors

router = APIRouter(tags=["Budget & Sponsors"])


@router.get("/budget", response_model=list[BudgetCategoryResponse])
def read_budget(db: Session = Depends(get_db)) -> list[BudgetCategoryResponse]:
    """Return stored budget categories without altering financial assumptions."""
    return list_budget_categories(db)


@router.get("/sponsors", response_model=list[SponsorResponse])
def read_sponsors(db: Session = Depends(get_db)) -> list[SponsorResponse]:
    """Return stored sponsor records."""
    return list_sponsors(db)
