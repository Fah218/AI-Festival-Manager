# Festival.AI — Data Quality Audit & Modeling Assumptions

This document records the consistency audit of the extracted frontend seed data (`frontend/src/data/festivalData.js`) and documents every missing field and assumption required for the future scheduling and crisis-optimization engine.

> **Source of Truth Policy:** All files in `backend/seed_data/` (`festival.json`, `events.json`, `venues.json`, `volunteers.json`, `budget.json`, `sponsors.json`, `initial_logs.json`, `crisis_scenarios.json`) preserve the original frontend values verbatim. No original costs, IDs, capacities, or assignments were altered.

---

## 1. Data Quality Audit Findings

### A. Budget Inconsistency (Critical Financial Discrepancy)
- **Observed Original Values:**
  - `festival.json` (`initialBudget`): **₹5,00,000** (`500000`)
  - `budget.json` (sum of `allocated` across `B1`–`B6`): **₹5,00,000** (`145000 + 130000 + 85000 + 65000 + 45000 + 30000`)
  - `budget.json` (sum of `spent` across `B1`–`B6`): **₹3,59,000** (`112000 + 95000 + 60000 + 48000 + 39000 + 5000`)
  - `events.json` (sum of `budget` across `E01`–`E30`): **₹7,52,500**
- **Discrepancy:** The sum of individual event budgets (**₹7,52,500**) exceeds `initialBudget` (**₹5,00,000**) by **₹2,52,500 (+50.5%)**.
- **Likely Causes:**
  1. Event-level `budget` values were authored independently of the ₹5,00,000 `INITIAL_BUDGET_ITEMS` cap, or
  2. Sponsor contributions (**₹2,75,000**) were intended to supplement the ₹5,00,000 base budget (`500000 + 275000 = 775000 >= 752500`).
- **Recommendation:** Do not silently modify event costs. In Step 2+, decide explicitly whether the solver enforces a ₹5,00,000 hard cap (requiring event cost scaling or cancellations) or a ₹7,75,000 combined pool (base + confirmed sponsors).

### B. Volunteer Assignment Wrap-Around & Status Mismatches
- **Observed Original Values:**
  - `volunteers.json` was generated in the frontend using `assignedEventId = E${(i % 30) + 1}` for `i = 0..49`.
  - `VOL-01`..`VOL-30` map 1-to-1 to `E01`..`E30`.
  - `VOL-31`..`VOL-50` (`i = 30..49`) wrap around to `E01`..`E20`, giving `E01`–`E20` **2 volunteers** each and `E21`–`E30` **1 volunteer** each.
- **Additional Inconsistencies:**
  - Sum of `volunteersCount` across all 30 events is **104**, whereas only **50** unique volunteers exist. Because events span 3 days and multiple time slots, volunteers must be reused across non-overlapping slots, or `volunteersCount` represents target headcount rather than dedicated 1-to-1 assignments.
  - `E02` (`Hackathon Kickoff: Build4Good`) has status `Completed`, and `LOG-103` states *"Volunteers reassigned to RoboWars"*, yet `VOL-02` and `VOL-32` still list `assignedEventId: "E02"` in `volunteers.json`.
  - Volunteer `shift` strings (`Morning (08:00 - 16:00)` / `Evening (14:00 - 22:00)`) do not specify festival day (`Day 1`–`Day 3`) and do not always align with the assigned event's `timeSlot` (e.g., `E10 Midnight CTF Cybersecurity` is at `10:00 PM`, while `VOL-10` and `VOL-40` have `Evening (14:00 - 22:00)`).
- **Recommendation:** Preserve original `assignedEventId` in seed data. In the future database/scheduler, treat `assignedEventId` as a primary assignment only and model shift-level/slot-level assignments in a many-to-many `event_volunteers` table.

### C. Demo Workshop Scenario Gap
- **Requirement:** Hackathon demo requires a workshop with **200 attendees** and candidate replacement venues with capacities of **120** (infeasible) and **220** (feasible).
- **Observed Original Values:**
  - No event in `events.json` has `expectedAttendees == 200` (closest workshops: `E21` at `220`, `E11` at `230`, `E06` at `150`, `E26` at `120`).
  - `V9` (`Conference Room C`) has capacity `120`, but no venue in `venues.json` has capacity `220` (closest: `V7` at `180`, `V3` at `250`).
- **Resolution:** Created an isolated demo scenario file [`demo_workshop_scenario.json`](file:///c:/Users/Muskan/AI-Festival-Manager/backend/seed_data/demo_workshop_scenario.json) with `DEMO-E01` (200 attendees) and candidate venues `DEMO-V120` (120) and `DEMO-V220` (220), leaving the 30 events and 10 venues untouched.

### D. Sponsor Contribution Accounting
- **Observed Original Values:**
  - `S1` (`ByteCraft Cloud`, Title Sponsor): `150000` (`Confirmed`)
  - `S2` (`VoltEnergy Drinks`, Co-Sponsor): `75000` (`Confirmed`)
  - `S3` (`FinEdge Capital`, Track Sponsor): `50000` (`Confirmed`)
  - **Total Confirmed Sponsorship:** **₹2,75,000**
- **Accounting Ambiguity:** It is unconfirmed whether ₹2,75,000 is *already included* inside `initialBudget` (₹5,00,000) or *additive* (making total funds ₹7,75,000). Note that `crisis_scenarios.json` includes *"VoltEnergy Drinks withdrew their ₹75,000 sponsorship. Rebalance non-essential event budgets..."*, which implies losing a sponsor reduces available budget by ₹75,000.
- **Policy:** Do **not** double-count sponsorship. Treat `initialBudget` (₹5,00,000) as the base pool until the accounting model is confirmed, and model sponsor withdrawal as a `-₹75,000` delta on the active budget cap.

### E. Event-to-Venue & Capacity Audit
- All 30 `venueId` references (`V1`–`V10`) are valid.
- All 30 events satisfy `expectedAttendees <= venue.capacity`.
- No exact `(venueId, timeSlot)` string collisions exist in `events.json`. However, without `durationMinutes`, partial time overlaps on the same venue and day cannot yet be verified.

---

## 2. Missing Fields & Modeling Assumptions

The following fields are absent from the original frontend data and will be needed by the future OR-Tools / scheduling engine. Original seed files omit them; proposed defaults are **unconfirmed** until approved.

| Missing Field | Entity | Why It Is Required | Proposed Default / Assumption | Status | Impact on Future Scheduling |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `durationMinutes` | Event | Detect partial time overlaps on the same venue/day and compute volunteer shift coverage. | `90` min for Workshops/Keynotes; `120` min for Tech/Gaming/Sports/Cultural; `180` min for Concerts/Hackathon Kickoff. | **Unconfirmed** | Without durations, two events on the same day (e.g. `10:30 AM` and `11:30 AM`) cannot be checked for overlap. |
| `priority` | Event | Decide which events to keep vs. reschedule/cancel during budget cuts or venue closures. | `1` (Critical) for Keynotes & Closing/Finale; `2` (High) for Tech/Sports; `3` (Medium) for Workshops/Gaming/Cultural. | **Unconfirmed** | Drives objective function weights when no zero-loss solution exists. |
| `minVolunteers` | Event | Hard lower bound for safe event execution when volunteers are reassigned. | `max(1, ceil(volunteersCount * 0.6))` or `volunteersCount` as ideal and `minVolunteers` as hard floor. | **Unconfirmed** | Prevents solver from stripping an event to 0 volunteers during crisis recovery. |
| `requiredFacilities` | Event | Ensure replacement venues have necessary equipment (e.g., `60 Gaming PCs`, `Safety Mesh`, `Concert Rig`). | Infer from `category` + original venue facilities, or map explicitly per event. | **Unconfirmed** | Prevents infeasible venue swaps (e.g., moving `Valorant Campus Cup` to a room without gaming PCs). |
| `skills` | Volunteer | Match volunteers to roles (`Tech Support`, `Medical`, `Security`, `Stage Ops`). | Derive primary skill from `volunteer.role` (1-to-1). | **Unconfirmed** | Ensures specialized events (Medical, Tech) receive qualified staff. |
| `dayAvailability` | Volunteer | Track which of the 3 festival days (`Day 1`, `Day 2`, `Day 3`) and shifts each volunteer can work. | Available all 3 days during their assigned `shift` (`Morning 08:00-16:00` or `Evening 14:00-22:00`). | **Unconfirmed** | Prevents double-booking a volunteer on overlapping events or off-shift hours (e.g., `10:00 PM` CTF). |
| `operatingCost` | Venue | Account for extra venue rental/setup cost when moving events between venues. | `0` for internal college venues (cost already in `event.budget` and `budget.json`). | **Unconfirmed** | Affects budget feasibility when relocating events to larger venues. |
| `budgetPoolModel` | Festival / Sponsor | Clarify whether `initialBudget` (₹5,00,000) includes or excludes `sponsors` (₹2,75,000). | Base cap = ₹5,00,000 (`budget.json`), or ₹7,75,000 if sponsors are additive. | **Unconfirmed** | Determines whether the initial schedule is already ₹2,52,500 over budget or ₹22,500 under budget. |

---

## 3. Step 2 Database Modeling Additions & Deferred Decisions

### Fields Introduced Through Modeling
- **`Festival`**: `id` (`String(32)`), `start_date`, `end_date`, `currency` (default `"INR"`), `created_at`, `updated_at`.
- **`Event`**: `setup_minutes` (default `0`), `cleanup_minutes` (default `0`), `duration_minutes` (nullable), `priority` (nullable `1..5`), `min_volunteers` (nullable), `required_facilities` (JSON list, default `[]`), `created_at`, `updated_at`. Original `volunteersCount` is mapped to `target_volunteers`, and original `budget` is mapped to `original_budget`.
- **`Volunteer` & `VolunteerAvailability`**: `skills` (JSON list, separate from `role`), plus structured `VolunteerAvailability` rows (`day_number` `1..3`, `start_time < end_time`, `availability_status`).
- **`ScheduleVersion`, `ScheduleEntry`, `VolunteerAssignment`**: Versioned scheduling tables separating immutable master data from per-version `venue_id`, `day_number`, `start_time`, `end_time`, `status`, `planned_cost`, and `cancellation_reason`.
- **`FinancialTransaction`, `Crisis`, `ChangeLog`**: Append-only financial ledger, crisis tracker (`budget_impact` signed `Numeric(12, 2)`), and explainable audit log (`previous_state` / `new_state` JSON).

### Decisions Intentionally Deferred to Step 3+
1. **Funding Pool Resolution (`₹5,00,000` vs. `₹7,75,000`)**: The schema supports both models via `Festival.initial_budget` and `FinancialTransaction` (`SponsorFunding` vs. `Expense`). No hardcoded funding rule is baked into the ORM.
2. **Completed-Event Immutability Enforcement**: Enforced at the service/solver layer in Step 3+ by locking `ScheduleEntry` rows whose prior version status is `Completed`.
3. **Seed Data Enrichment & DB Initialization**: Engine/session setup, Alembic/DDL initialization, and loading `backend/seed_data/*.json` into SQLite are deferred to Step 3.

---

## 4. Step 4 Data Enrichment Decisions (Resolved vs. Unresolved)

### Resolved & Applied Deterministically in `app/db/seed.py`
| Field | Resolution / Rationale | Status |
| :--- | :--- | :--- |
| `Event.duration_minutes` | `90` min (`Keynote`, `Workshop`); `120` min (`Tech`, `Gaming`, `Sports`, `Cultural`), except `E10` (`Midnight CTF Cybersecurity`, `10:00 PM`) which uses `90` min (`22:00–23:30`) so `ScheduleEntry.end_time` matches `duration_minutes` exactly without crossing midnight or silently truncating at `23:59`. | **Proposed Default (Applied)** |
| `Event.setup_minutes` / `cleanup_minutes` | `setup_minutes`: `15` (`Keynote`, `Workshop`, `Gaming`), `30` (`Tech`, `Sports`, `Cultural`); `cleanup_minutes`: `15` across all events. | **Proposed Default (Applied)** |
| `Event.priority` | `1` (Critical) for `Keynote` and `E30` Grand Finale Concert; `2` (High) for `Tech` & `Sports`; `3` (Medium) for `Workshop`, `Gaming`, & non-finale `Cultural`. | **Proposed Default (Applied)** |
| `Event.min_volunteers` | `max(1, ceil(target_volunteers * 0.6))` (`volunteersCount` preserved as `target_volunteers`), keeping minimum staffing distinct from target staffing. | **Proposed Default (Applied)** |
| `Event.required_facilities` | Set to `[]` for the 30 base events because `events.json` does not specify equipment requirements and category-level guesses conflicted with actual `V1`–`V10` facility strings (e.g., `Dolby Audio` vs. `PA System`). The solver and validator still enforce `required_facilities` strictly whenever specified. | **Resolved (Source-Consistent)** |
| `Venue.operating_cost` | `0.00` INR for internal college venues (venue costs are not itemized separately in `budget.json`). | **Proposed Default (Applied)** |
| `Volunteer.skills` & `VolunteerAvailability` | `skills` derived from `role` (`ROLE_SKILLS`); 3 `VolunteerAvailability` rows (`day_number` 1–3) parsed from `shift` (`08:00–16:00` or `14:00–22:00`). | **Derived from Source** |
| `VolunteerAssignment` on `Completed` events | `VOL-01`/`VOL-31` (`E01`) and `VOL-02`/`VOL-32` (`E02`) are recorded with `assignment_status="Completed"` instead of `"Assigned"`, so completed events do not tie up active volunteer capacity. | **Resolved (Source-Consistent)** |
| `FinancialTransaction` separation | `SponsorFunding` (`Actual`: ₹2,75,000), category `Expense` (`Actual`: ₹3,59,000), and event `Expense` (`Planned`: ₹7,52,500) stored as distinct transaction types/statuses to prevent double-counting. | **Resolved** |

### Still Unresolved (Preserved Without Fabrication)
1. **₹5,00,000 vs. ₹7,75,000 Funding Pool Model:** Confirmed sponsorships (₹2,75,000) are stored in `sponsors` and `SponsorFunding` transactions without assuming they are additive to `Festival.initial_budget` (₹5,00,000).
2. **Event Budget Sum (₹7,52,500) vs. Initial Budget (₹5,00,000):** Original event budgets are preserved verbatim as `Event.original_budget` and `Planned` transactions; no costs were altered.
3. **Demo Workshop (`DEMO-E01`, 200 attendees):** Remains isolated in `backend/seed_data/demo_workshop_scenario.json` and is not mixed into the 30-event festival dataset.

---

## 5. Step 7 Crisis & Ongoing-Event Policies
1. **Ongoing Event Relocation Policy:** `Completed` events (`E01`, `E02`) remain strictly immutable under all crises. `Ongoing` events (`E03`, `E04`) remain locked to their current venue/slot by default, **except** when a `VenueClosure` crisis marks their assigned venue non-`Open` — in which case they are unlocked for relocation to a valid `Open` venue (or cancelled if infeasible).
2. **Sequential Crisis Baseline:** Every crisis is evaluated against the latest `Active` `ScheduleVersion` (never overwriting prior versions); any `Cancelled` event from an earlier crisis remains `Cancelled` in subsequent crises.
3. **Budget & Sponsor Crisis Accounting:** `BudgetReduction` enforces `revised_budget` via `BudgetPolicy.INITIAL_BUDGET` without modifying `Festival.initial_budget` or `Event.original_budget`. `SponsorWithdrawal` records a `Withdrawal` `FinancialTransaction` and only reduces the solver budget cap when `budget_policy` is explicitly non-`UNCONSTRAINED` or `revised_budget` is supplied.

---

## 6. Step 9.3A.1 — Approved Financial Accounting Model (Resolved)
1. **Starting Available Budget (`₹5,00,000`):** `Festival.initial_budget` (`₹5,00,000`) is the active starting available scheduling budget. Both `generate_and_persist_schedule()` and `CrisisCreateRequest` now default to `BudgetPolicy.INITIAL_BUDGET`.
2. **Historical Actual Spending (`₹3,59,000`):** The 6 `Actual` `Expense` transactions (`B1`–`B6`) are preserved separately as historical category spend and are **never** deducted from the `₹5,00,000` scheduling budget.
3. **Sponsor Contributions (`₹2,75,000`):** Recorded separately in `sponsors` and `SponsorFunding` transactions and **not** automatically added to `₹5,00,000`.
4. **Cumulative Sponsor Withdrawals & Explicit `BudgetReduction`:**
   - `crisis_service._compute_current_budget()` computes the live cap from `festival.initial_budget` plus all prior `Resolved` `SponsorWithdrawal` and `BudgetReduction` `budget_impact` deltas in chronological order.
   - A `SponsorWithdrawal` reduces the *current* cap cumulatively (`budget_impact = revised - current`), and an explicit `BudgetReduction` sets the exact `revised_budget` (`budget_impact = revised_budget - current`) without re-subtracting earlier withdrawals.
