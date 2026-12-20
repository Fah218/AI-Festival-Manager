"""Pydantic v2 response schemas for Festival.AI read-only APIs."""

from __future__ import annotations

from datetime import date, time
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    status: str
    database: str


class FestivalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    edition: str
    start_date: date
    end_date: date
    total_attendees: int
    initial_budget: Decimal
    current_available_budget: Decimal
    currency: str
    venue_count: int
    event_count: int
    volunteer_count: int


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    name: str
    category: str
    speaker: str
    expected_attendees: int
    original_budget: Decimal
    duration_minutes: int | None
    setup_minutes: int
    cleanup_minutes: int
    priority: int | None
    target_volunteers: int
    min_volunteers: int | None
    required_facilities: list[str]
    status: str | None = None
    venue_id: str | None = None
    day_number: int | None = None
    start_time: time | None = None
    end_time: time | None = None


class EventStatusUpdateRequest(BaseModel):
    status: Literal["Ongoing", "Completed", "Cancelled"]
    reason: str | None = None


class EventStatusUpdateResponse(BaseModel):
    event: EventResponse
    message: str


class VenueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    name: str
    venue_type: str
    capacity: int
    status: str
    floor: str
    facilities: list[str]
    operating_cost: Decimal | None


class VolunteerResponse(BaseModel):
    """Public volunteer representation (omits personal phone number)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    name: str
    role: str
    skills: list[str]
    status: str


class BudgetCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    category: str
    allocated: Decimal
    actual_spent: Decimal
    status: str


class SponsorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    name: str
    tier: str
    contribution: Decimal
    status: str
