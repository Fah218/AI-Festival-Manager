"""Independent schedule validator (does not trust solver output blindly)."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from .types import (
    BudgetPolicy,
    ScheduledEventResult,
    ScheduleResult,
    SchedulingProblem,
    ValidationResult,
    ValidationViolation,
)


def _intervals_overlap(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def validate_schedule(
    problem: SchedulingProblem,
    result: ScheduleResult,
) -> ValidationResult:
    """Independently verify all hard scheduling, staffing, immutability, and budget constraints."""
    violations: list[ValidationViolation] = []

    events_by_id = {e.id: e for e in problem.events}
    venues_by_id = {v.id: v for v in problem.venues}
    vols_by_id = {v.id: v for v in problem.volunteers}
    scheduled_by_id: dict[str, ScheduledEventResult] = {}

    venue_occupancy_slots: dict[tuple[str, int], list[ScheduledEventResult]] = defaultdict(list)
    vol_work_slots: dict[tuple[str, int], list[ScheduledEventResult]] = defaultdict(list)

    for entry in result.scheduled_events:
        if entry.event_id in scheduled_by_id:
            violations.append(
                ValidationViolation(
                    violation_type="DUPLICATE_EVENT",
                    event_id=entry.event_id,
                    explanation=f"Event {entry.event_id} appears multiple times in schedule.",
                )
            )
            continue
        scheduled_by_id[entry.event_id] = entry

        event = events_by_id.get(entry.event_id)
        if event is None:
            violations.append(
                ValidationViolation(
                    violation_type="UNKNOWN_EVENT",
                    event_id=entry.event_id,
                    explanation=f"Unknown event ID {entry.event_id}.",
                )
            )
            continue

        # 1. Completed / Ongoing immutability
        if event.is_locked_for_venues(venues_by_id):
            if (
                entry.venue_id != event.original_venue_id
                or entry.day_number != event.original_day
                or entry.start_minute != event.original_start_minute
                or entry.status != event.status
            ):
                violations.append(
                    ValidationViolation(
                        violation_type="IMMUTABLE_EVENT_MODIFIED",
                        event_id=event.id,
                        venue_id=entry.venue_id,
                        explanation=f"{event.status} event {event.id} was modified from its locked baseline.",
                    )
                )

        # 2. Duration & midnight-crossing checks
        if entry.start_minute < 0 or entry.end_minute > 1440 or entry.end_minute <= entry.start_minute:
            violations.append(
                ValidationViolation(
                    violation_type="INVALID_TIME_WINDOW",
                    event_id=event.id,
                    explanation=(
                        f"Event {event.id} has invalid or midnight-crossing interval "
                        f"[{entry.start_minute}, {entry.end_minute}]."
                    ),
                )
            )
        if (entry.end_minute - entry.start_minute) != event.duration_minutes:
            violations.append(
                ValidationViolation(
                    violation_type="DURATION_MISMATCH",
                    event_id=event.id,
                    explanation=(
                        f"Event {event.id} scheduled duration {entry.end_minute - entry.start_minute}m "
                        f"!= expected {event.duration_minutes}m."
                    ),
                )
            )

        expected_occ_start = entry.start_minute - event.setup_minutes
        expected_occ_end = entry.end_minute + event.cleanup_minutes
        if (
            entry.occupancy_start_minute != expected_occ_start
            or entry.occupancy_end_minute != expected_occ_end
        ):
            violations.append(
                ValidationViolation(
                    violation_type="BUFFER_MISMATCH",
                    event_id=event.id,
                    explanation=f"Event {event.id} occupancy window does not include setup/cleanup buffers.",
                )
            )

        # 3. Venue checks (exists, Open, capacity, facilities)
        venue = venues_by_id.get(entry.venue_id)
        if venue is None:
            violations.append(
                ValidationViolation(
                    violation_type="UNKNOWN_VENUE",
                    event_id=event.id,
                    venue_id=entry.venue_id,
                    explanation=f"Unknown venue ID {entry.venue_id}.",
                )
            )
        else:
            if event.status != "Completed":
                if venue.status != "Open":
                    violations.append(
                        ValidationViolation(
                            violation_type="VENUE_NOT_OPEN",
                            event_id=event.id,
                            venue_id=venue.id,
                            explanation=f"Venue {venue.id} has status '{venue.status}', cannot host {event.id}.",
                        )
                    )
                if event.expected_attendees > venue.capacity:
                    violations.append(
                        ValidationViolation(
                            violation_type="CAPACITY_EXCEEDED",
                            event_id=event.id,
                            venue_id=venue.id,
                            explanation=(
                                f"Event {event.id} ({event.expected_attendees} attendees) exceeds "
                                f"venue {venue.id} capacity ({venue.capacity})."
                            ),
                        )
                    )
                missing_fac = set(event.required_facilities) - set(venue.facilities)
                if missing_fac:
                    violations.append(
                        ValidationViolation(
                            violation_type="MISSING_FACILITIES",
                            event_id=event.id,
                            venue_id=venue.id,
                            explanation=f"Venue {venue.id} lacks required facilities {sorted(missing_fac)} for {event.id}.",
                        )
                    )
            venue_occupancy_slots[(venue.id, entry.day_number)].append(entry)

        # 4. Volunteer staffing & availability (skip live shift re-check for Completed historical events)
        if event.status != "Completed":
            if len(entry.volunteer_ids) < event.min_volunteers:
                violations.append(
                    ValidationViolation(
                        violation_type="UNDERSTAFFED",
                        event_id=event.id,
                        explanation=(
                            f"Event {event.id} has {len(entry.volunteer_ids)} volunteers, "
                            f"below min_volunteers ({event.min_volunteers})."
                        ),
                    )
                )
            if len(set(entry.volunteer_ids)) != len(entry.volunteer_ids):
                violations.append(
                    ValidationViolation(
                        violation_type="DUPLICATE_VOLUNTEER_ON_EVENT",
                        event_id=event.id,
                        explanation=f"Duplicate volunteer assigned to event {event.id}.",
                    )
                )
            for vol_id in entry.volunteer_ids:
                vol = vols_by_id.get(vol_id)
                if vol is None:
                    violations.append(
                        ValidationViolation(
                            violation_type="UNKNOWN_VOLUNTEER",
                            event_id=event.id,
                            volunteer_id=vol_id,
                            explanation=f"Unknown volunteer ID {vol_id}.",
                        )
                    )
                    continue
                if vol.status == "Unavailable":
                    violations.append(
                        ValidationViolation(
                            violation_type="VOLUNTEER_UNAVAILABLE",
                            event_id=event.id,
                            volunteer_id=vol_id,
                            explanation=f"Volunteer {vol_id} has status 'Unavailable'.",
                        )
                    )
                covers_shift = any(
                    aw.day_number == entry.day_number
                    and aw.start_minute <= entry.start_minute
                    and aw.end_minute >= entry.end_minute
                    for aw in vol.availabilities
                )
                if not covers_shift:
                    violations.append(
                        ValidationViolation(
                            violation_type="OUTSIDE_VOLUNTEER_SHIFT",
                            event_id=event.id,
                            volunteer_id=vol_id,
                            explanation=(
                                f"Volunteer {vol_id} is not available on Day {entry.day_number} "
                                f"for [{entry.start_minute}, {entry.end_minute}]."
                            ),
                        )
                    )
                vol_work_slots[(vol_id, entry.day_number)].append(entry)

    # 5. Locked events must always be present in scheduled_events
    for event in problem.events:
        if event.is_locked_for_venues(venues_by_id) and event.id not in scheduled_by_id:
            violations.append(
                ValidationViolation(
                    violation_type="LOCKED_EVENT_DROPPED",
                    event_id=event.id,
                    explanation=f"{event.status} event {event.id} must not be dropped from schedule.",
                )
            )

    # 6. Venue occupancy overlap checks (using setup + cleanup buffers)
    for (venue_id, day_num), entries in venue_occupancy_slots.items():
        ordered = sorted(entries, key=lambda x: x.occupancy_start_minute)
        for i in range(len(ordered) - 1):
            a, b = ordered[i], ordered[i + 1]
            if _intervals_overlap(
                a.occupancy_start_minute,
                a.occupancy_end_minute,
                b.occupancy_start_minute,
                b.occupancy_end_minute,
            ):
                violations.append(
                    ValidationViolation(
                        violation_type="VENUE_OVERLAP",
                        event_id=f"{a.event_id},{b.event_id}",
                        venue_id=venue_id,
                        explanation=(
                            f"Events {a.event_id} and {b.event_id} overlap in venue {venue_id} "
                            f"on Day {day_num} (including setup/cleanup buffers)."
                        ),
                    )
                )

    # 7. Volunteer double-booking checks
    for (vol_id, day_num), entries in vol_work_slots.items():
        ordered = sorted(entries, key=lambda x: x.start_minute)
        for i in range(len(ordered) - 1):
            a, b = ordered[i], ordered[i + 1]
            if _intervals_overlap(a.start_minute, a.end_minute, b.start_minute, b.end_minute):
                violations.append(
                    ValidationViolation(
                        violation_type="VOLUNTEER_DOUBLE_BOOKED",
                        event_id=f"{a.event_id},{b.event_id}",
                        volunteer_id=vol_id,
                        explanation=(
                            f"Volunteer {vol_id} is double-booked on Day {day_num} "
                            f"for {a.event_id} and {b.event_id}."
                        ),
                    )
                )

    # 8. Budget policy check (only when an explicit budget cap policy is configured)
    total_cost = sum((e.planned_cost for e in result.scheduled_events), Decimal("0.00"))
    if problem.budget_policy == BudgetPolicy.INITIAL_BUDGET:
        if total_cost > problem.initial_budget:
            violations.append(
                ValidationViolation(
                    violation_type="BUDGET_EXCEEDED",
                    explanation=(
                        f"Total planned cost ₹{total_cost:,.2f} exceeds initial_budget "
                        f"₹{problem.initial_budget:,.2f}."
                    ),
                )
            )
    elif problem.budget_policy == BudgetPolicy.COMBINED_WITH_CONFIRMED_SPONSORS:
        cap = problem.initial_budget + problem.confirmed_sponsor_total
        if total_cost > cap:
            violations.append(
                ValidationViolation(
                    violation_type="BUDGET_EXCEEDED",
                    explanation=(
                        f"Total planned cost ₹{total_cost:,.2f} exceeds combined budget "
                        f"₹{cap:,.2f}."
                    ),
                )
            )

    return ValidationResult(is_valid=len(violations) == 0, violations=tuple(violations))
