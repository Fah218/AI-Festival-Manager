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


class EventVolunteerAssignmentResponse(BaseModel):
    volunteer_id: str
    volunteer_name: str
    assigned_role: str
    assignment_status: str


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
    assigned_volunteers: list[EventVolunteerAssignmentResponse] = []
    assigned_volunteer_count: int = 0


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


class VolunteerEventAssignmentResponse(BaseModel):
    event_id: str
    event_name: str
    day_number: int | None = None
    start_time: time | None = None
    end_time: time | None = None
    venue_id: str | None = None
    assigned_role: str
    assignment_status: str


class VolunteerAvailabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    day_number: int
    start_time: time
    end_time: time
    availability_status: str


class VolunteerResponse(BaseModel):
    """Public volunteer representation (omits personal phone number)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    festival_id: str
    name: str
    role: str
    skills: list[str]
    status: str
    assigned_events: list[VolunteerEventAssignmentResponse] = []
    availabilities: list[VolunteerAvailabilityResponse] = []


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
