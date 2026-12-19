"""Pydantic v2 schemas for Step 7 crisis management and adaptive rescheduling."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.scheduler.types import BudgetPolicy

CrisisTypeLiteral = Literal[
    "SpeakerCancellation",
    "VenueClosure",
    "SponsorWithdrawal",
    "BudgetReduction",
]


class CrisisCreateRequest(BaseModel):
    crisis_type: CrisisTypeLiteral
    description: str = Field(..., min_length=1)
    affected_event_id: str | None = None
    affected_venue_ids: list[str] = Field(default_factory=list)
    affected_sponsor_id: str | None = None
    revised_budget: Decimal | None = Field(default=None, ge=0)
    budget_policy: BudgetPolicy = BudgetPolicy.INITIAL_BUDGET


class MovedEventImpact(BaseModel):
    event_id: str
    event_name: str
    from_venue_id: str | None
    to_venue_id: str
    from_day: int | None
    to_day: int
    from_start: str | None
    to_start: str
    reason: str


class CancelledEventImpact(BaseModel):
    event_id: str
    event_name: str
    reason: str


class CrisisImpactReport(BaseModel):
    crisis_id: int | None = None
    crisis_type: str
    description: str
    overall_status: str  # "RESOLVED" | "FAILED_INFEASIBLE"
    affected_event_id: str | None = None
    affected_venue_ids: list[str] = Field(default_factory=list)
    affected_sponsor_id: str | None = None
    events_moved: list[MovedEventImpact] = Field(default_factory=list)
    events_cancelled: list[CancelledEventImpact] = Field(default_factory=list)
    events_unchanged: list[str] = Field(default_factory=list)
    previous_budget_limit: Decimal | None = None
    revised_budget_limit: Decimal | None = None
    total_planned_cost: Decimal = Decimal("0.00")
    unassigned_volunteer_count: int = 0
    previous_version_number: int | None = None
    new_version_number: int | None = None
    validation_passed: bool = False
    diagnostics: str = ""


class CrisisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    festival_id: str
    crisis_type: str
    description: str
    affected_event_id: str | None
    affected_venue_id: str | None
    affected_sponsor_id: str | None
    budget_impact: Decimal
    status: str
    created_at: datetime
    resolved_at: datetime | None


class ChangeLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    festival_id: str
    schedule_version_id: int | None
    crisis_id: int | None
    event_id: str | None
    change_type: str
    previous_state: dict[str, Any] | None
    new_state: dict[str, Any] | None
    reason: str
    created_at: datetime
