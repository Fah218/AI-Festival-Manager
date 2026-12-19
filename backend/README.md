# Festival.AI — Backend (Step 1: Data Extraction & Preparation)

## Purpose
This directory contains the extracted, validated seed data and data-quality documentation for **Festival.AI**, an AI-powered college festival crisis management system.

In **Step 1**, the existing frontend dataset ([`frontend/src/data/festivalData.js`](file:///c:/Users/Muskan/AI-Festival-Manager/frontend/src/data/festivalData.js)) is treated as the single source of truth and extracted into structured JSON files without altering original IDs, costs, capacities, or assignments.

## Folder Structure

```text
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                       # FastAPI application, CORS config, /api router
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                   # Per-request get_db() session dependency
│   │   └── routes/
│   │       ├── __init__.py           # /api router aggregation
│   │       ├── health.py             # GET /api/health
│   │       ├── festival.py           # GET /api/festival
│   │       ├── events.py             # GET /api/events, GET /api/events/{event_id}
│   │       ├── venues.py             # GET /api/venues, GET /api/venues/{venue_id}
│   │       ├── volunteers.py         # GET /api/volunteers, GET /api/volunteers/{volunteer_id}
│   │       └── finance.py            # GET /api/budget, GET /api/sponsors
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── festival.py               # Pydantic v2 response models
│   ├── services/
│   │   ├── __init__.py
│   │   └── read_service.py           # Read-only SQLAlchemy query service
│   ├── db/
│   │   ├── __init__.py               # Exports DB config, engine, session, init_db
│   │   ├── config.py                 # DATABASE_URL env config & default backend/festival.db
│   │   ├── session.py                # SQLAlchemy 2.0 engine, PRAGMA foreign_keys=ON, SessionLocal, get_session
│   │   ├── init_db.py                # Idempotent Base.metadata.create_all() initializer
│   │   └── seed.py                   # Deterministic data enrichment & safe SQLite seeder
│   └── models/
│       ├── __init__.py               # Exports all 13 SQLAlchemy 2.0 ORM models
│       ├── base.py                   # Declarative Base and TimestampMixin
│       ├── festival.py               # Festival
│       ├── event.py                  # Event (master data)
│       ├── venue.py                  # Venue
│       ├── volunteer.py              # Volunteer & VolunteerAvailability
│       ├── sponsor.py                # Sponsor
│       ├── budget.py                 # BudgetCategory
│       ├── financial_transaction.py  # FinancialTransaction ledger
│       ├── schedule.py               # ScheduleVersion, ScheduleEntry, VolunteerAssignment
│       ├── crisis.py                 # Crisis
│       └── change_log.py             # ChangeLog
├── seed_data/
│   ├── festival.json                 # Festival metadata (FESTIVAL_META)
│   ├── events.json                   # 30 events (INITIAL_EVENTS)
│   ├── venues.json                   # 10 venues (INITIAL_VENUES)
│   ├── volunteers.json               # 50 volunteers (INITIAL_VOLUNTEERS)
│   ├── budget.json                   # 6 budget categories (INITIAL_BUDGET_ITEMS)
│   ├── sponsors.json                 # 3 sponsors (INITIAL_SPONSORS)
│   ├── initial_logs.json             # 3 initial decision logs (INITIAL_LOGS)
│   ├── crisis_scenarios.json         # 3 preset crisis prompts (PRESET_CRISES)
│   ├── demo_workshop_scenario.json   # Isolated 200-attendee workshop demo fixture
│   └── README.md                     # Schemas and entity relationships
├── scripts/
│   └── validate_seed_data.py         # Read-only seed data validator
├── tests/
│   ├── test_api.py                 # FastAPI TestClient read-only API tests
│   ├── test_db_setup.py              # Isolated SQLite config, FK, session, and init_db tests
│   ├── test_models.py                # Model metadata, FK, and constraint tests
│   ├── test_scheduler.py           # CP-SAT solver, validator, and persistence tests
│   └── test_seed.py                  # Enrichment, idempotency, and rollback seeding tests
├── DATA_ASSUMPTIONS.md               # Consistency audit & scheduling assumptions
├── PROMPTS.md                        # AI-assisted development log
└── README.md                         # This file
```

## Running the Validation Script

Requires Python 3.10+ (no external packages needed):

```powershell
python backend/scripts/validate_seed_data.py
```

The script checks:
- Exact entity counts (30 events, 10 venues, 50 volunteers).
- Unique IDs and valid JSON structure.
- Referential integrity (`event.venueId`, `volunteer.assignedEventId`, sponsor mentions).
- Positive venue capacities, non-negative costs/attendee counts, and valid statuses.
- Emits critical errors (exit code `1`), warnings (exit code `0`), missing scheduling fields, and dataset statistics.

## Current Data Limitations

See [`DATA_ASSUMPTIONS.md`](file:///c:/Users/Muskan/AI-Festival-Manager/backend/DATA_ASSUMPTIONS.md) for the full audit. Key findings:
1. **Budget discrepancy:** Event budgets sum to **₹7,52,500**, exceeding `initialBudget` (**₹5,00,000**) by **₹2,52,500**.
2. **Sponsor accounting:** **₹2,75,000** in confirmed sponsorships is unconfirmed as either included in or additive to the ₹5,00,000 base budget.
3. **Volunteer wrap-around:** `VOL-31`–`VOL-50` reuse `E01`–`E20` (`i % 30`), and `VOL-02`/`VOL-32` remain assigned to `Completed` event `E02`.
4. **Missing scheduler fields:** Events lack `durationMinutes`, `priority`, `minVolunteers`, and `requiredFacilities`; volunteers lack `skills` and `dayAvailability`.

## Database Architecture (Step 2)

The ORM layer in `backend/app/models/` uses **SQLAlchemy 2.0** declarative mappings with explicit foreign keys (`ondelete="RESTRICT"` on historical entities), `CheckConstraint`s, and `UniqueConstraint`s. No engine, session, or migration logic is bound yet (deferred to Step 3).

### Models & Responsibilities
- **Master Data:** `Festival`, `Event` (preserves `E01`–`E30`), `Venue` (`V1`–`V10`), `Volunteer` (`VOL-01`–`VOL-50`), `VolunteerAvailability` (day 1–3 time windows), `Sponsor` (`S1`–`S3`), `BudgetCategory` (`B1`–`B6`).
- **Financial Ledger:** `FinancialTransaction` separates `Planned`, `Committed`, and `Actual` expenses from `SponsorFunding`, `Refund`, and `Withdrawal` entries.
- **Versioned Scheduling:** `ScheduleVersion` (chained via `parent_version_id`), `ScheduleEntry` (one row per `(schedule_version_id, event_id)`), and `VolunteerAssignment` (per-entry volunteer assignments) preserve full historical schedules across crisis re-optimizations.
- **Crisis & Audit:** `Crisis` records disruptions; `ChangeLog` records `previous_state`, `new_state`, and `reason` for explainability.

### Running Model & Database Tests

```powershell
Push-Location backend; python -m pytest tests/ -v; Pop-Location
```

## SQLite Database Setup & Initialization (Step 3)

### Configuration
- Controlled via the `DATABASE_URL` environment variable.
- If `DATABASE_URL` is unset or empty, defaults to `sqlite:///<repo>/backend/festival.db` (resolved relative to `backend/app/db/config.py`, independent of current working directory).
- SQLite connections automatically execute `PRAGMA foreign_keys=ON` on connect and use `check_same_thread=False`.
- Sessions are managed via `SessionLocal` and the `get_session()` context manager in [`session.py`](file:///c:/Users/Muskan/AI-Festival-Manager/backend/app/db/session.py), which rolls back on error and always closes the session.

### Initializing the Database
Creates all 13 tables safely (`Base.metadata.create_all()`) without inserting any seed data (idempotent; safe to run multiple times):

```powershell
Push-Location backend; python -m app.db.init_db; Pop-Location
```

### Seeding Festival Data (Step 4)
Loads `backend/seed_data/*.json`, applies deterministic scheduling enrichments, and populates SQLite in a single transaction:

```powershell
Push-Location backend; python -m app.db.seed; Pop-Location
```

- **Safe repeated-seeding behavior:** If `FEST-2026` already exists in the database, `python -m app.db.seed` skips insertion without duplicating or overwriting existing records.
- **Intentional reset:** Pass `--reset` only when you explicitly want to clear and re-seed the database (`python -m app.db.seed --reset`).
- **Demo isolation:** `demo_workshop_scenario.json` is kept separate and is not seeded into the 30-event festival dataset.

## FastAPI Server & Read-Only APIs (Step 5)

### Running the API Server
From `backend/`:

```powershell
Push-Location backend; uvicorn app.main:app --reload --port 8000; Pop-Location
```

- **Interactive Swagger UI:** `http://127.0.0.1:8000/docs`
- **OpenAPI Schema:** `http://127.0.0.1:8000/openapi.json`
- **CORS:** Configured via `CORS_ORIGINS` env var (defaults to `http://localhost:5173,http://127.0.0.1:5173`).

### Available Endpoints
- `GET /api/health` — API + SQLite connectivity check (`200` connected, `503` disconnected)
- `GET /api/festival` — Festival metadata with live event, venue, and volunteer counts
- `GET /api/events` — List events (optional `?status=` and `?category=` filters)
- `GET /api/events/{event_id}` — Single event by ID (`404` if missing)
- `GET /api/venues` — List all venues
- `GET /api/venues/{venue_id}` — Single venue by ID (`404` if missing)
- `GET /api/volunteers` — List all volunteers (omits personal `phone` numbers)
- `GET /api/volunteers/{volunteer_id}` — Single volunteer by ID (`404` if missing)
- `GET /api/budget` — Stored budget categories
- `GET /api/sponsors` — Stored sponsor records

## Initial Scheduling Engine (Step 6)

### Architecture (`backend/app/services/scheduler/`)
- **`types.py`**: Immutable dataclasses (`SchedulingProblem`, `ScheduleResult`, `BudgetPolicy`, `SolverStatus`, `ValidationResult`).
- **`cpsat_solver.py`**: Google OR-Tools CP-SAT model enforcing venue capacity, `Open` status, `required_facilities`, venue occupancy `[start - setup, end + cleanup]` no-overlap, volunteer availability `[start, end]` shifts, `min_volunteers` hard floor, volunteer no-double-booking, and `Completed`/`Ongoing` event immutability.
- **`validator.py`**: Independent `validate_schedule(problem, result)` checking all hard constraints before any schedule can be accepted or persisted.
- **`persistence.py`**: `generate_and_persist_schedule(session, ...)` loads from SQLite, runs solver + validator, and saves a new `ScheduleVersion` (`Active`) while marking the prior version `Superseded` without modifying historical entries.

### Running Initial Schedule Generation
```powershell
Push-Location backend; python -c "from app.db.session import SessionLocal, get_session; from app.services.scheduler import generate_and_persist_schedule; s_ctx = get_session(SessionLocal); ..."; Pop-Location
```
Or via Python:
```python
from app.db.session import SessionLocal, get_session
from app.services.scheduler import BudgetPolicy, generate_and_persist_schedule

with get_session(SessionLocal) as session:
    result, version = generate_and_persist_schedule(
        session, budget_policy=BudgetPolicy.UNCONSTRAINED
    )
```

## Crisis Management & Adaptive Rescheduling (Step 7)

### Supported Crisis Types
- `SpeakerCancellation` — Marks the affected event `Cancelled` (completed events cannot be cancelled) and re-optimizes remaining events.
- `VenueClosure` — Marks one or more venues `Closed` and re-optimizes affected events onto valid `Open` alternatives (including `Ongoing` events if their venue closes; `Completed` events remain immutable).
- `SponsorWithdrawal` — Marks the sponsor `Withdrawn`, records a `Withdrawal` `FinancialTransaction`, and optionally re-optimizes under a reduced budget cap.
- `BudgetReduction` — Re-optimizes the latest active schedule under an explicit `revised_budget` cap (`BudgetPolicy.INITIAL_BUDGET`), cancelling lower-priority events if needed.

### Crisis & Log Endpoints
- `POST /api/crises` — Validates and processes a crisis against the latest `Active` `ScheduleVersion`, returning a structured `CrisisImpactReport` (`200` on `RESOLVED`, `400` on invalid input, `409` on `FAILED_INFEASIBLE` with full rollback).
- `GET /api/crises` — Lists recorded crises.
- `GET /api/logs` — Lists explainable `ChangeLog` entries.

## Future Backend Usage (Step 8+)
In upcoming steps (pending approval), these seed JSON files will:
1. Populate the SQLite database via SQLAlchemy models and a deterministic seed loader.
2. Feed the Google OR-Tools constraint-programming scheduler for initial scheduling and crisis re-optimization (venue closures, speaker cancellations, sponsor withdrawals, budget cuts).
3. Support FastAPI endpoints consumed by the React frontend.
