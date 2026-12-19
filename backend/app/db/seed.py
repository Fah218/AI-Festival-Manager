"""Deterministic data enrichment and database seeding from backend/seed_data/*.json."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.config import BACKEND_DIR
from app.db.init_db import init_db
from app.db.session import SessionLocal, get_session
from app.models import (
    BudgetCategory,
    ChangeLog,
    Crisis,
    Event,
    Festival,
    FinancialTransaction,
    ScheduleEntry,
    ScheduleVersion,
    Sponsor,
    Venue,
    Volunteer,
    VolunteerAssignment,
    VolunteerAvailability,
)

DEFAULT_SEED_DIR = BACKEND_DIR / "seed_data"
FESTIVAL_ID = "FEST-2026"

# Documented enrichment mappings (see backend/DATA_ASSUMPTIONS.md)
# Event-specific duration overrides where category default would cross midnight
EVENT_DURATION_OVERRIDES: dict[str, int] = {
    "E10": 90,  # 22:00 -> 23:30 (avoids midnight wrap / silent truncation)
}

CATEGORY_DURATION_MINUTES: dict[str, int] = {
    "Keynote": 90,
    "Workshop": 90,
    "Tech": 120,
    "Gaming": 120,
    "Sports": 120,
    "Cultural": 120,
}

CATEGORY_SETUP_MINUTES: dict[str, int] = {
    "Keynote": 15,
    "Workshop": 15,
    "Gaming": 15,
    "Tech": 30,
    "Sports": 30,
    "Cultural": 30,
}

CATEGORY_PRIORITY: dict[str, int] = {
    "Keynote": 1,
    "Tech": 2,
    "Sports": 2,
    "Workshop": 3,
    "Gaming": 3,
    "Cultural": 3,
}

CATEGORY_REQUIRED_FACILITIES: dict[str, list[str]] = {
    "Keynote": ["PA System", "AC"],
    "Workshop": ["Projector", "High-Speed WiFi"],
    "Tech": ["High-Speed WiFi", "Power Strips"],
    "Gaming": ["1Gbps LAN"],
    "Sports": ["Scoreboard"],
    "Cultural": ["PA System"],
}

ROLE_SKILLS: dict[str, list[str]] = {
    "Stage Ops": ["Stage Ops", "AV Setup"],
    "Crowd Control": ["Crowd Control", "Queue Management"],
    "Tech Support": ["Tech Support", "Networking"],
    "Hospitality": ["Hospitality", "Guest Relations"],
    "Security": ["Security", "Access Control"],
    "Medical": ["Medical", "First Aid"],
}


class SeedValidationError(ValueError):
    """Raised when seed JSON files are missing, malformed, or lack required fields."""


@dataclass(frozen=True)
class SeedResult:
    """Summary of a seeding run."""

    status: str  # "seeded" or "skipped"
    counts: dict[str, int]


def _load_json(seed_dir: Path, filename: str) -> Any:
    path = seed_dir / filename
    if not path.exists():
        raise SeedValidationError(f"Missing required seed file: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as exc:
        raise SeedValidationError(f"Invalid JSON in {filename}: {exc}") from exc


def _require_fields(record: dict[str, Any], fields: tuple[str, ...], context: str) -> None:
    for field in fields:
        if field not in record:
            raise SeedValidationError(f"{context} missing required field '{field}'.")


def _parse_time_slot(time_slot: str, duration_minutes: int) -> tuple[int, time, time]:
    """Parse 'Day 1 • 09:30 AM' into (day_number, start_time, end_time)."""
    try:
        day_part, time_part = [p.strip() for p in time_slot.split("•", maxsplit=1)]
        day_number = int(day_part.replace("Day", "").strip())
        start_dt = datetime.strptime(time_part, "%I:%M %p")
    except Exception as exc:
        raise SeedValidationError(f"Invalid event timeSlot format: {time_slot!r}") from exc

    end_dt = start_dt + timedelta(minutes=duration_minutes)
    if end_dt.date() > start_dt.date():
        raise SeedValidationError(
            f"Event timeSlot {time_slot!r} with duration {duration_minutes}m crosses midnight."
        )
    return day_number, start_dt.time(), end_dt.time()


def _parse_shift_window(shift: str) -> tuple[time, time]:
    """Parse 'Morning (08:00 - 16:00)' into (08:00, 16:00)."""
    try:
        inside = shift.split("(", maxsplit=1)[1].rstrip(")")
        start_str, end_str = [s.strip() for s in inside.split("-", maxsplit=1)]
        return (
            datetime.strptime(start_str, "%H:%M").time(),
            datetime.strptime(end_str, "%H:%M").time(),
        )
    except Exception as exc:
        raise SeedValidationError(f"Invalid volunteer shift format: {shift!r}") from exc


def _load_and_validate_seed_bundle(seed_dir: Path) -> dict[str, Any]:
    festival = _load_json(seed_dir, "festival.json")
    venues = _load_json(seed_dir, "venues.json")
    events = _load_json(seed_dir, "events.json")
    volunteers = _load_json(seed_dir, "volunteers.json")
    budget = _load_json(seed_dir, "budget.json")
    sponsors = _load_json(seed_dir, "sponsors.json")
    logs = _load_json(seed_dir, "initial_logs.json")

    if not isinstance(festival, dict):
        raise SeedValidationError("festival.json must be a JSON object.")
    _require_fields(
        festival,
        ("name", "edition", "dates", "totalAttendees", "initialBudget"),
        "festival.json",
    )

    for name, data, req in (
        ("venues.json", venues, ("id", "name", "type", "capacity", "status", "floor", "facilities")),
        (
            "events.json",
            events,
            ("id", "name", "category", "venueId", "timeSlot", "status", "speaker", "budget", "expectedAttendees", "volunteersCount"),
        ),
        ("volunteers.json", volunteers, ("id", "name", "role", "assignedEventId", "shift", "status", "phone")),
        ("budget.json", budget, ("id", "category", "allocated", "spent", "status")),
        ("sponsors.json", sponsors, ("id", "name", "tier", "contribution", "status")),
        ("initial_logs.json", logs, ("id", "timestamp", "type", "actor", "title", "description", "impact")),
    ):
        if not isinstance(data, list):
            raise SeedValidationError(f"{name} must be a JSON array.")
        for idx, item in enumerate(data):
            if not isinstance(item, dict):
                raise SeedValidationError(f"{name}[{idx}] must be an object.")
            _require_fields(item, req, f"{name}[{idx}]")

    return {
        "festival": festival,
        "venues": venues,
        "events": events,
        "volunteers": volunteers,
        "budget": budget,
        "sponsors": sponsors,
        "logs": logs,
    }


def _clear_existing_data(session: Session) -> None:
    """Delete records in reverse foreign-key dependency order (explicit --reset only)."""
    for model in (
        ChangeLog,
        Crisis,
        VolunteerAssignment,
        ScheduleEntry,
        ScheduleVersion,
        FinancialTransaction,
        VolunteerAvailability,
        Volunteer,
        Event,
        Venue,
        Sponsor,
        BudgetCategory,
        Festival,
    ):
        session.execute(delete(model))


def seed_database(
    session: Session,
    seed_dir: Path = DEFAULT_SEED_DIR,
    *,
    reset: bool = False,
) -> SeedResult:
    """
    Validate and seed festival data into SQLite within a transaction.

    If FESTIVAL_ID already exists and reset=False, exits safely without modifying
    or duplicating existing records.
    """
    bundle = _load_and_validate_seed_bundle(seed_dir)

    existing = session.scalar(select(Festival.id).where(Festival.id == FESTIVAL_ID))
    if existing is not None:
        if not reset:
            return SeedResult(status="skipped", counts={})
        _clear_existing_data(session)

    fest_data = bundle["festival"]
    festival = Festival(
        id=FESTIVAL_ID,
        name=fest_data["name"],
        edition=fest_data["edition"],
        start_date=date(2026, 12, 19),
        end_date=date(2026, 12, 21),
        total_attendees=int(fest_data["totalAttendees"]),
        initial_budget=Decimal(str(fest_data["initialBudget"])),
        currency="INR",
    )
    session.add(festival)
    session.flush()

    for v in bundle["venues"]:
        session.add(
            Venue(
                id=v["id"],
                festival_id=FESTIVAL_ID,
                name=v["name"],
                venue_type=v["type"],
                capacity=int(v["capacity"]),
                status=v["status"],
                floor=v["floor"],
                facilities=list(v["facilities"]),
                operating_cost=Decimal("0.00"),
            )
        )

    event_status_by_id: dict[str, str] = {}
    parsed_slots: dict[str, tuple[int, time, time]] = {}
    for e in bundle["events"]:
        category = e["category"]
        duration = EVENT_DURATION_OVERRIDES.get(
            e["id"], CATEGORY_DURATION_MINUTES.get(category, 90)
        )
        setup = CATEGORY_SETUP_MINUTES.get(category, 15)
        priority = 1 if e["id"] == "E30" else CATEGORY_PRIORITY.get(category, 3)
        target_vols = int(e["volunteersCount"])
        min_vols = max(1, math.ceil(target_vols * 0.6)) if target_vols > 0 else 0

        event_status_by_id[e["id"]] = e["status"]
        parsed_slots[e["id"]] = _parse_time_slot(e["timeSlot"], duration)

        session.add(
            Event(
                id=e["id"],
                festival_id=FESTIVAL_ID,
                name=e["name"],
                category=category,
                speaker=e["speaker"],
                expected_attendees=int(e["expectedAttendees"]),
                original_budget=Decimal(str(e["budget"])),
                target_volunteers=target_vols,
                duration_minutes=duration,
                setup_minutes=setup,
                cleanup_minutes=15,
                priority=priority,
                min_volunteers=min_vols,
                required_facilities=[],
            )
        )

    for b in bundle["budget"]:
        session.add(
            BudgetCategory(
                id=b["id"],
                festival_id=FESTIVAL_ID,
                category=b["category"],
                allocated=Decimal(str(b["allocated"])),
                actual_spent=Decimal(str(b["spent"])),
                status=b["status"],
            )
        )

    for s in bundle["sponsors"]:
        session.add(
            Sponsor(
                id=s["id"],
                festival_id=FESTIVAL_ID,
                name=s["name"],
                tier=s["tier"],
                contribution=Decimal(str(s["contribution"])),
                status=s["status"],
            )
        )

    for vol in bundle["volunteers"]:
        shift_start, shift_end = _parse_shift_window(vol["shift"])
        session.add(
            Volunteer(
                id=vol["id"],
                festival_id=FESTIVAL_ID,
                name=vol["name"],
                role=vol["role"],
                skills=ROLE_SKILLS.get(vol["role"], [vol["role"]]),
                phone=vol["phone"],
                status=vol["status"],
            )
        )
        for day_num in (1, 2, 3):
            session.add(
                VolunteerAvailability(
                    volunteer_id=vol["id"],
                    day_number=day_num,
                    start_time=shift_start,
                    end_time=shift_end,
                    availability_status="Available",
                )
            )

    session.flush()

    # Baseline ScheduleVersion v1
    sv1 = ScheduleVersion(
        festival_id=FESTIVAL_ID,
        version_number=1,
        status="Active",
        parent_version_id=None,
        change_summary="Initial baseline schedule imported from seed_data",
    )
    session.add(sv1)
    session.flush()

    entry_by_event_id: dict[str, ScheduleEntry] = {}
    for e in bundle["events"]:
        day_num, start_t, end_t = parsed_slots[e["id"]]
        entry = ScheduleEntry(
            schedule_version_id=sv1.id,
            event_id=e["id"],
            venue_id=e["venueId"],
            day_number=day_num,
            start_time=start_t,
            end_time=end_t,
            status=e["status"],
            planned_cost=Decimal(str(e["budget"])),
        )
        session.add(entry)
        entry_by_event_id[e["id"]] = entry
    session.flush()

    for vol in bundle["volunteers"]:
        target_eid = vol["assignedEventId"]
        entry = entry_by_event_id.get(target_eid)
        if entry is None:
            raise SeedValidationError(
                f"Volunteer {vol['id']} references unknown event {target_eid!r}."
            )
        assign_status = (
            "Completed" if event_status_by_id.get(target_eid) == "Completed" else "Assigned"
        )
        session.add(
            VolunteerAssignment(
                schedule_entry_id=entry.id,
                volunteer_id=vol["id"],
                assigned_role=vol["role"],
                assignment_status=assign_status,
            )
        )

    # Financial ledger: separate sponsor funding, actual category spend, and planned event budgets
    tx_count = 0
    for s in bundle["sponsors"]:
        session.add(
            FinancialTransaction(
                festival_id=FESTIVAL_ID,
                sponsor_id=s["id"],
                transaction_type="SponsorFunding",
                transaction_status="Actual" if s["status"] == "Confirmed" else "Planned",
                amount=Decimal(str(s["contribution"])),
                description=f"{s['name']} ({s['tier']}) sponsorship",
            )
        )
        tx_count += 1

    for b in bundle["budget"]:
        session.add(
            FinancialTransaction(
                festival_id=FESTIVAL_ID,
                budget_category_id=b["id"],
                transaction_type="Expense",
                transaction_status="Actual",
                amount=Decimal(str(b["spent"])),
                description=f"Actual expenditure recorded for {b['category']}",
            )
        )
        tx_count += 1

    for e in bundle["events"]:
        session.add(
            FinancialTransaction(
                festival_id=FESTIVAL_ID,
                event_id=e["id"],
                transaction_type="Expense",
                transaction_status="Planned",
                amount=Decimal(str(e["budget"])),
                description=f"Planned event budget for {e['name']}",
            )
        )
        tx_count += 1

    for log in bundle["logs"]:
        session.add(
            ChangeLog(
                festival_id=FESTIVAL_ID,
                schedule_version_id=sv1.id,
                change_type=log["type"],
                previous_state=None,
                new_state={"title": log["title"], "impact": log["impact"], "actor": log["actor"]},
                reason=f"[{log['id']} | {log['timestamp']}] {log['description']}",
            )
        )

    session.commit()

    return SeedResult(
        status="seeded",
        counts={
            "festivals": 1,
            "venues": len(bundle["venues"]),
            "events": len(bundle["events"]),
            "volunteers": len(bundle["volunteers"]),
            "volunteer_availabilities": len(bundle["volunteers"]) * 3,
            "budget_categories": len(bundle["budget"]),
            "sponsors": len(bundle["sponsors"]),
            "schedule_versions": 1,
            "schedule_entries": len(bundle["events"]),
            "volunteer_assignments": len(bundle["volunteers"]),
            "financial_transactions": tx_count,
            "change_logs": len(bundle["logs"]),
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Festival.AI SQLite database.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Explicitly clear existing festival records before re-seeding.",
    )
    args = parser.parse_args()

    init_db()
    with get_session(SessionLocal) as session:
        result = seed_database(session, reset=args.reset)

    if result.status == "skipped":
        print("Database already seeded (FEST-2026 exists). Skipping without overwriting.")
    else:
        print("Database seeded successfully:", result.counts)


if __name__ == "__main__":
    main()
