#!/usr/bin/env python3
"""
Seed Data Validation Script for Festival.AI (Step 1).

Validates structural integrity, referential integrity, domain constraints,
and reports critical errors, warnings, missing optional scheduling fields,
and dataset statistics without modifying any source data.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SEED_DIR = Path(__file__).resolve().parent.parent / "seed_data"

VALID_EVENT_STATUSES = {"Completed", "Ongoing", "Scheduled", "Cancelled"}
VALID_VENUE_STATUSES = {"Open", "Closed", "Maintenance"}
VALID_VOLUNTEER_STATUSES = {"Active", "Standby", "Break"}
VALID_SPONSOR_STATUSES = {"Confirmed", "Pending", "Withdrawn"}


class ValidationReport:
    """Collects critical errors, warnings, missing optional info, and stats."""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.missing_optional: list[str] = []
        self.stats: dict[str, Any] = {}

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def info_missing(self, msg: str) -> None:
        self.missing_optional.append(msg)


def load_json(path: Path, report: ValidationReport) -> Any:
    """Load and parse a JSON file, recording a critical error on failure."""
    if not path.exists():
        report.error(f"Missing required seed file: {path.name}")
        return None
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        report.error(f"Invalid JSON in {path.name}: {exc}")
        return None


def check_unique_ids(
    items: list[dict[str, Any]], entity_name: str, report: ValidationReport
) -> set[str]:
    """Verify every item has a non-empty unique 'id' field."""
    seen: set[str] = set()
    for idx, item in enumerate(items):
        item_id = item.get("id")
        if not item_id or not isinstance(item_id, str):
            report.error(f"{entity_name}[{idx}] is missing a valid string 'id'.")
            continue
        if item_id in seen:
            report.error(f"Duplicate {entity_name} id detected: '{item_id}'.")
        seen.add(item_id)
    return seen


def validate_festival(festival: Any, report: ValidationReport) -> None:
    if not isinstance(festival, dict):
        report.error("festival.json must be a JSON object.")
        return
    required = [
        "name",
        "edition",
        "dates",
        "totalAttendees",
        "initialBudget",
        "totalVolunteers",
        "totalVenues",
        "totalEvents",
    ]
    for field in required:
        if field not in festival:
            report.error(f"festival.json missing required field '{field}'.")
    if isinstance(festival.get("initialBudget"), (int, float)) and festival["initialBudget"] < 0:
        report.error("festival.json 'initialBudget' cannot be negative.")


def validate_venues(venues: Any, report: ValidationReport) -> dict[str, dict[str, Any]]:
    if not isinstance(venues, list):
        report.error("venues.json must be a JSON array.")
        return {}
    if len(venues) != 10:
        report.error(f"Expected exactly 10 venues, found {len(venues)}.")

    venue_ids = check_unique_ids(venues, "venue", report)
    if len(venue_ids) != 10:
        report.error(f"Expected 10 unique venue IDs, found {len(venue_ids)}.")

    required = ["id", "name", "type", "capacity", "status", "floor", "facilities"]
    venue_map: dict[str, dict[str, Any]] = {}
    for v in venues:
        vid = v.get("id", "<unknown>")
        for field in required:
            if field not in v:
                report.error(f"Venue '{vid}' missing required field '{field}'.")
        cap = v.get("capacity")
        if not isinstance(cap, (int, float)) or cap <= 0:
            report.error(f"Venue '{vid}' must have positive capacity, got {cap!r}.")
        status = v.get("status")
        if status not in VALID_VENUE_STATUSES:
            report.error(f"Venue '{vid}' has invalid status {status!r}.")
        if not isinstance(v.get("facilities"), list):
            report.error(f"Venue '{vid}' 'facilities' must be a list.")
        if vid in venue_ids:
            venue_map[vid] = v

        if "operatingCost" not in v:
            pass  # Summarized once below

    report.info_missing(
        "Venues lack 'operatingCost' and 'availableSlots' fields needed for cost-aware scheduling."
    )
    return venue_map


def validate_events(
    events: Any, venue_map: dict[str, dict[str, Any]], report: ValidationReport
) -> dict[str, dict[str, Any]]:
    if not isinstance(events, list):
        report.error("events.json must be a JSON array.")
        return {}
    if len(events) != 30:
        report.error(f"Expected exactly 30 events, found {len(events)}.")

    event_ids = check_unique_ids(events, "event", report)
    if len(event_ids) != 30:
        report.error(f"Expected 30 unique event IDs, found {len(event_ids)}.")

    required = [
        "id",
        "name",
        "category",
        "venueId",
        "timeSlot",
        "status",
        "speaker",
        "budget",
        "expectedAttendees",
        "volunteersCount",
    ]
    event_map: dict[str, dict[str, Any]] = {}
    slot_venue: dict[tuple[str, str], list[str]] = defaultdict(list)

    for e in events:
        eid = e.get("id", "<unknown>")
        for field in required:
            if field not in e:
                report.error(f"Event '{eid}' missing required field '{field}'.")

        status = e.get("status")
        if status not in VALID_EVENT_STATUSES:
            report.error(f"Event '{eid}' has invalid status {status!r}.")

        for num_field in ("budget", "expectedAttendees", "volunteersCount"):
            val = e.get(num_field)
            if not isinstance(val, (int, float)) or val < 0:
                report.error(f"Event '{eid}' '{num_field}' must be non-negative, got {val!r}.")

        vid = e.get("venueId")
        if vid not in venue_map:
            report.error(f"Event '{eid}' references unknown venueId '{vid}'.")
        else:
            cap = venue_map[vid].get("capacity", 0)
            att = e.get("expectedAttendees", 0)
            if isinstance(att, (int, float)) and att > cap:
                report.error(
                    f"Event '{eid}' expectedAttendees ({att}) exceeds venue '{vid}' capacity ({cap})."
                )

        if vid and e.get("timeSlot"):
            slot_venue[(vid, e["timeSlot"])].append(eid)

        if eid in event_ids:
            event_map[eid] = e

    for (vid, slot), eids in slot_venue.items():
        if len(eids) > 1:
            report.error(f"Time slot collision at venue '{vid}' ({slot}): {eids}")

    report.info_missing(
        "Events lack 'durationMinutes', 'priority', 'minVolunteers', and 'requiredFacilities' fields."
    )
    return event_map


def validate_volunteers(
    volunteers: Any, event_map: dict[str, dict[str, Any]], report: ValidationReport
) -> None:
    if not isinstance(volunteers, list):
        report.error("volunteers.json must be a JSON array.")
        return
    if len(volunteers) != 50:
        report.error(f"Expected exactly 50 volunteers, found {len(volunteers)}.")

    vol_ids = check_unique_ids(volunteers, "volunteer", report)
    if len(vol_ids) != 50:
        report.error(f"Expected 50 unique volunteer IDs, found {len(vol_ids)}.")

    required = ["id", "name", "role", "assignedEventId", "shift", "status", "phone"]
    assigned_counts: Counter[str] = Counter()

    for vol in volunteers:
        vid = vol.get("id", "<unknown>")
        for field in required:
            if field not in vol:
                report.error(f"Volunteer '{vid}' missing required field '{field}'.")
        status = vol.get("status")
        if status not in VALID_VOLUNTEER_STATUSES:
            report.error(f"Volunteer '{vid}' has invalid status {status!r}.")
        eid = vol.get("assignedEventId")
        if eid not in event_map:
            report.error(f"Volunteer '{vid}' references unknown assignedEventId '{eid}'.")
        else:
            assigned_counts[eid] += 1

    # Known data quality checks (warnings, not critical errors)
    reused_events = sorted([eid for eid, cnt in assigned_counts.items() if cnt > 1])
    if reused_events:
        report.warn(
            f"Volunteer assignment wrap-around: {len(reused_events)} events ({reused_events[0]}..{reused_events[-1]}) "
            f"have 2 volunteers assigned while E21..E30 have 1 (due to i % 30 generation logic for VOL-31..VOL-50)."
        )

    completed_with_vols = [
        eid for eid, cnt in assigned_counts.items()
        if eid in event_map and event_map[eid].get("status") == "Completed" and cnt > 0
    ]
    if completed_with_vols:
        report.warn(
            f"Completed events still have volunteers assigned in seed data: {completed_with_vols} "
            f"(e.g., LOG-103 notes E02 volunteers were reassigned to RoboWars)."
        )

    report.info_missing(
        "Volunteers lack 'skills' and 'dayAvailability' fields needed for shift/skill matching."
    )


def validate_budget_and_sponsors(
    festival: dict[str, Any] | None,
    events: list[dict[str, Any]],
    budget: Any,
    sponsors: Any,
    crises: Any,
    report: ValidationReport,
) -> None:
    if not isinstance(budget, list):
        report.error("budget.json must be a JSON array.")
    else:
        check_unique_ids(budget, "budget_item", report)
        for item in budget:
            bid = item.get("id", "<unknown>")
            for field in ("id", "category", "allocated", "spent", "status"):
                if field not in item:
                    report.error(f"Budget item '{bid}' missing required field '{field}'.")
            for num_field in ("allocated", "spent"):
                val = item.get(num_field)
                if not isinstance(val, (int, float)) or val < 0:
                    report.error(f"Budget item '{bid}' '{num_field}' must be non-negative, got {val!r}.")

    sponsor_names: set[str] = set()
    if not isinstance(sponsors, list):
        report.error("sponsors.json must be a JSON array.")
    else:
        check_unique_ids(sponsors, "sponsor", report)
        for s in sponsors:
            sid = s.get("id", "<unknown>")
            for field in ("id", "name", "tier", "contribution", "status"):
                if field not in s:
                    report.error(f"Sponsor '{sid}' missing required field '{field}'.")
            contrib = s.get("contribution")
            if not isinstance(contrib, (int, float)) or contrib < 0:
                report.error(f"Sponsor '{sid}' contribution must be non-negative, got {contrib!r}.")
            if s.get("status") not in VALID_SPONSOR_STATUSES:
                report.error(f"Sponsor '{sid}' has invalid status {s.get('status')!r}.")
            if isinstance(s.get("name"), str):
                sponsor_names.add(s["name"])

    # Cross-check sponsor mentions in preset crisis scenarios
    if isinstance(crises, list):
        for idx, c in enumerate(crises):
            prompt = c.get("prompt", "")
            if "VoltEnergy Drinks" in prompt and "VoltEnergy Drinks" not in sponsor_names:
                report.error(f"crisis_scenarios[{idx}] references unknown sponsor 'VoltEnergy Drinks'.")

    # Financial consistency warnings
    if festival and events:
        initial_budget = festival.get("initialBudget", 0)
        total_event_cost = sum(e.get("budget", 0) for e in events if isinstance(e.get("budget"), (int, float)))
        if total_event_cost > initial_budget:
            diff = total_event_cost - initial_budget
            report.warn(
                f"Budget inconsistency: sum of event budgets (₹{total_event_cost:,}) exceeds "
                f"initialBudget (₹{initial_budget:,}) by ₹{diff:,}."
            )
        if isinstance(sponsors, list):
            total_sponsor = sum(s.get("contribution", 0) for s in sponsors if isinstance(s.get("contribution"), (int, float)))
            report.warn(
                f"Sponsor accounting ambiguity: total sponsor contributions are ₹{total_sponsor:,}. "
                f"Confirm whether this is already inside ₹{initial_budget:,} or additive (₹{initial_budget + total_sponsor:,})."
            )

    if events:
        total_req_vols = sum(e.get("volunteersCount", 0) for e in events if isinstance(e.get("volunteersCount"), (int, float)))
        if total_req_vols > 50:
            report.warn(
                f"Aggregate event volunteersCount ({total_req_vols}) exceeds total unique volunteers (50); "
                f"volunteers must be scheduled across non-overlapping time slots."
            )

        has_200 = any(e.get("expectedAttendees") == 200 for e in events)
        if not has_200:
            report.warn(
                "No event in events.json has expectedAttendees == 200 (see demo_workshop_scenario.json for isolated demo)."
            )


def validate_logs_and_crises(logs: Any, crises: Any, report: ValidationReport) -> None:
    if not isinstance(logs, list):
        report.error("initial_logs.json must be a JSON array.")
    else:
        check_unique_ids(logs, "log", report)
        for item in logs:
            lid = item.get("id", "<unknown>")
            for field in ("id", "timestamp", "type", "actor", "title", "description", "impact"):
                if field not in item:
                    report.error(f"Log '{lid}' missing required field '{field}'.")

    if not isinstance(crises, list):
        report.error("crisis_scenarios.json must be a JSON array.")
    else:
        for idx, c in enumerate(crises):
            for field in ("label", "prompt"):
                if field not in c:
                    report.error(f"crisis_scenarios[{idx}] missing required field '{field}'.")


def main() -> int:
    report = ValidationReport()

    festival = load_json(SEED_DIR / "festival.json", report)
    venues = load_json(SEED_DIR / "venues.json", report)
    events = load_json(SEED_DIR / "events.json", report)
    volunteers = load_json(SEED_DIR / "volunteers.json", report)
    budget = load_json(SEED_DIR / "budget.json", report)
    sponsors = load_json(SEED_DIR / "sponsors.json", report)
    logs = load_json(SEED_DIR / "initial_logs.json", report)
    crises = load_json(SEED_DIR / "crisis_scenarios.json", report)

    validate_festival(festival, report)
    venue_map = validate_venues(venues, report) if venues is not None else {}
    event_map = validate_events(events, venue_map, report) if events is not None else {}
    if volunteers is not None:
        validate_volunteers(volunteers, event_map, report)
    validate_budget_and_sponsors(
        festival if isinstance(festival, dict) else None,
        events if isinstance(events, list) else [],
        budget,
        sponsors,
        crises,
        report,
    )
    validate_logs_and_crises(logs, crises, report)

    # Compute dataset statistics
    total_event_cost = sum(e.get("budget", 0) for e in events) if isinstance(events, list) else 0
    total_allocated = sum(b.get("allocated", 0) for b in budget) if isinstance(budget, list) else 0
    total_spent = sum(b.get("spent", 0) for b in budget) if isinstance(budget, list) else 0
    total_sponsors = sum(s.get("contribution", 0) for s in sponsors) if isinstance(sponsors, list) else 0
    event_statuses = dict(Counter(e.get("status") for e in events)) if isinstance(events, list) else {}
    vol_statuses = dict(Counter(v.get("status") for v in volunteers)) if isinstance(volunteers, list) else {}

    print("=" * 64)
    print("Festival.AI — Seed Data Validation Report")
    print("=" * 64)
    print(f"Seed directory : {SEED_DIR}")
    print(f"Events         : {len(events) if isinstance(events, list) else 0} (statuses: {event_statuses})")
    print(f"Venues         : {len(venues) if isinstance(venues, list) else 0}")
    print(f"Volunteers     : {len(volunteers) if isinstance(volunteers, list) else 0} (statuses: {vol_statuses})")
    print(f"Budget Items   : {len(budget) if isinstance(budget, list) else 0} (allocated: ₹{total_allocated:,}, spent: ₹{total_spent:,})")
    print(f"Event Cost Sum : ₹{total_event_cost:,}")
    print(f"Sponsors       : {len(sponsors) if isinstance(sponsors, list) else 0} (contributions: ₹{total_sponsors:,})")
    print(f"Initial Logs   : {len(logs) if isinstance(logs, list) else 0}")
    print(f"Preset Crises  : {len(crises) if isinstance(crises, list) else 0}")
    print("-" * 64)

    print(f"CRITICAL ERRORS ({len(report.errors)}):")
    if not report.errors:
        print("  None")
    else:
        for err in report.errors:
            print(f"  [ERROR] {err}")

    print(f"\nWARNINGS ({len(report.warnings)}):")
    if not report.warnings:
        print("  None")
    else:
        for w in report.warnings:
            print(f"  [WARN]  {w}")

    print(f"\nMISSING OPTIONAL SCHEDULING FIELDS ({len(report.missing_optional)}):")
    for m in report.missing_optional:
        print(f"  [INFO]  {m}")

    print("=" * 64)
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
