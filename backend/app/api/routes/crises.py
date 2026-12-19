"""Crisis management and change-log API endpoints (Step 7)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.crisis import (
    ChangeLogResponse,
    CrisisCreateRequest,
    CrisisImpactReport,
    CrisisResponse,
)
from app.services.crisis_service import (
    CrisisValidationError,
    list_change_logs,
    list_crises,
    process_crisis,
)

router = APIRouter(tags=["Crises & Logs"])


@router.post("/crises", response_model=CrisisImpactReport)
def submit_crisis(
    payload: CrisisCreateRequest,
    db: Session = Depends(get_db),
) -> CrisisImpactReport | JSONResponse:
    """Process a crisis against the latest active schedule and return an impact report."""
    try:
        report = process_crisis(db, payload)
    except CrisisValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    if report.overall_status != "RESOLVED":
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content=report.model_dump(mode="json"),
        )
    return report


@router.get("/crises", response_model=list[CrisisResponse])
def read_crises(db: Session = Depends(get_db)) -> list[CrisisResponse]:
    """List recorded crises."""
    return list_crises(db)


@router.get("/logs", response_model=list[ChangeLogResponse])
def read_logs(db: Session = Depends(get_db)) -> list[ChangeLogResponse]:
    """List explainable schedule and crisis change logs."""
    return list_change_logs(db)
