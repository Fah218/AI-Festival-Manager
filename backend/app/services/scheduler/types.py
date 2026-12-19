"""Data structures for the CP-SAT scheduling engine and independent validator."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum


class SolverStatus(str, Enum):
    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
    MODEL_INVALID = "MODEL_INVALID"


class BudgetPolicy(str, Enum):
    """Explicit, configurable budget policy for scheduling."""

    UNCONSTRAINED = "UNCONSTRAINED"  # Report total cost; do not enforce an unconfirmed cap
    INITIAL_BUDGET = "INITIAL_BUDGET"  # Scheduled cost <= festival.initial_budget
    COMBINED_WITH_CONFIRMED_SPONSORS = "COMBINED_WITH_CONFIRMED_SPONSORS"  # initial + confirmed sponsors


@dataclass(frozen=True)
class AvailabilityWindow:
    day_number: int
    start_minute: int  # Minutes from 00:00 (e.g., 480 = 08:00)
    end_minute: int


@dataclass(frozen=True)
class VenueSpec:
    id: str
    name: str
    capacity: int
    status: str  # Open | Closed | Maintenance
    facilities: tuple[str, ...]


@dataclass(frozen=True)
class VolunteerSpec:
    id: str
    name: str
    role: str
    status: str
    availabilities: tuple[AvailabilityWindow, ...]


@dataclass(frozen=True)
class EventSpec:
    id: str
    name: str
    category: str
    expected_attendees: int
    original_budget: Decimal
    duration_minutes: int
    setup_minutes: int
    cleanup_minutes: int
    priority: int  # 1 (highest) .. 5 (lowest)
    min_volunteers: int
    target_volunteers: int
    required_facilities: tuple[str, ...]
    status: str  # Completed | Ongoing | Scheduled | Cancelled
    original_venue_id: str | None = None
    original_day: int | None = None
    original_start_minute: int | None = None
    locked_volunteer_ids: tuple[str, ...] = ()

    @property
    def is_locked(self) -> bool:
        return self.status in {"Completed", "Ongoing"}

    def is_locked_for_venues(self, venues_by_id: dict[str, VenueSpec]) -> bool:
        """Completed events are always locked; Ongoing events unlock if their venue is not Open."""
        if self.status == "Completed":
            return True
        if self.status == "Ongoing":
            ov = venues_by_id.get(self.original_venue_id or "")
            return ov is not None and ov.status == "Open"
        return False


@dataclass(frozen=True)
class SchedulingProblem:
    festival_id: str
    events: tuple[EventSpec, ...]
    venues: tuple[VenueSpec, ...]
    volunteers: tuple[VolunteerSpec, ...]
    initial_budget: Decimal = Decimal("0.00")
    confirmed_sponsor_total: Decimal = Decimal("0.00")
    budget_policy: BudgetPolicy = BudgetPolicy.UNCONSTRAINED
    operating_start_minute: int = 8 * 60  # 08:00
    operating_end_minute: int = 22 * 60  # 22:00
    slot_step_minutes: int = 30


@dataclass(frozen=True)
class ScheduledEventResult:
    event_id: str
    venue_id: str
    day_number: int
    start_minute: int
    end_minute: int
    occupancy_start_minute: int
    occupancy_end_minute: int
    status: str
    planned_cost: Decimal
    volunteer_ids: tuple[str, ...]


@dataclass(frozen=True)
class UnassignedEventInfo:
    event_id: str
    reason: str


@dataclass(frozen=True)
class ValidationViolation:
    violation_type: str
    explanation: str
    event_id: str | None = None
    venue_id: str | None = None
    volunteer_id: str | None = None


@dataclass(frozen=True)
class ValidationResult:
    is_valid: bool
    violations: tuple[ValidationViolation, ...] = ()


@dataclass(frozen=True)
class ScheduleResult:
    status: SolverStatus
    scheduled_events: tuple[ScheduledEventResult, ...] = ()
    unassigned_events: tuple[UnassignedEventInfo, ...] = ()
    total_planned_cost: Decimal = Decimal("0.00")
    objective_value: float | None = None
    solve_time_seconds: float = 0.0
    diagnostics: str = ""
    validation: ValidationResult | None = None
