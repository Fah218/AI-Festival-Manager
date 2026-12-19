"""Google OR-Tools CP-SAT scheduling engine and independent validator."""

from .cpsat_solver import solve_schedule
from .persistence import generate_and_persist_schedule, load_problem_from_db, persist_schedule_result
from .types import (
    AvailabilityWindow,
    BudgetPolicy,
    EventSpec,
    ScheduledEventResult,
    ScheduleResult,
    SchedulingProblem,
    SolverStatus,
    UnassignedEventInfo,
    ValidationResult,
    ValidationViolation,
    VenueSpec,
    VolunteerSpec,
)
from .validator import validate_schedule

__all__ = [
    "AvailabilityWindow",
    "BudgetPolicy",
    "EventSpec",
    "ScheduledEventResult",
    "ScheduleResult",
    "SchedulingProblem",
    "SolverStatus",
    "UnassignedEventInfo",
    "ValidationResult",
    "ValidationViolation",
    "VenueSpec",
    "VolunteerSpec",
    "solve_schedule",
    "validate_schedule",
    "load_problem_from_db",
    "persist_schedule_result",
    "generate_and_persist_schedule",
]
