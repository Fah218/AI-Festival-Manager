# Seed Data Schemas & Entity Relationships

All JSON files in `backend/seed_data/` are extracted verbatim from [`frontend/src/data/festivalData.js`](file:///c:/Users/Muskan/AI-Festival-Manager/frontend/src/data/festivalData.js) (except [`demo_workshop_scenario.json`](file:///c:/Users/Muskan/AI-Festival-Manager/backend/seed_data/demo_workshop_scenario.json), which is an isolated hackathon demo fixture).

## Entity Relationship Overview

```text
festival.json (1)
   ├── venues.json (10) ◄──[venueId]──── events.json (30)
   ├── volunteers.json (50) ──[assignedEventId]──► events.json (30)
   ├── budget.json (6 category allocations)
   ├── sponsors.json (3)
   ├── initial_logs.json (3)
   └── crisis_scenarios.json (3)
```

---

## File Schemas

### `festival.json`
Single JSON object representing festival-level metadata (`FESTIVAL_META`).
- `name` (string): Festival title.
- `edition` (string): Edition label.
- `dates` (string): Festival date range.
- `totalAttendees` (int): Expected total attendees (`5000`).
- `initialBudget` (int): Base budget in INR (`500000`).
- `totalVolunteers` (int): Expected volunteer count (`50`).
- `totalVenues` (int): Expected venue count (`10`).
- `totalEvents` (int): Expected event count (`30`).

### `venues.json`
Array of 10 venue objects (`INITIAL_VENUES`).
- `id` (string, PK): `V1`–`V10`.
- `name` (string): Venue name.
- `type` (string): `Indoor` | `Outdoor`.
- `capacity` (int): Maximum attendee capacity (`> 0`).
- `status` (string): `Open` | `Closed` | `Maintenance`.
- `floor` (string): Building/area location.
- `facilities` (string[]): Available equipment/features.

### `events.json`
Array of 30 event objects (`INITIAL_EVENTS`).
- `id` (string, PK): `E01`–`E30`.
- `name` (string): Event title.
- `category` (string): `Keynote` | `Tech` | `Gaming` | `Cultural` | `Workshop` | `Sports`.
- `venueId` (string, FK → `venues.id`): Assigned venue.
- `timeSlot` (string): Day and start time (e.g., `"Day 1 • 09:30 AM"`).
- `status` (string): `Completed` | `Ongoing` | `Scheduled` | `Cancelled`.
- `speaker` (string): Speaker, performer, or organizer.
- `budget` (int): Event cost in INR (`>= 0`).
- `expectedAttendees` (int): Expected headcount (`>= 0`, `<= venue.capacity`).
- `volunteersCount` (int): Required volunteer headcount (`>= 0`).

### `volunteers.json`
Array of 50 volunteer objects (`INITIAL_VOLUNTEERS`).
- `id` (string, PK): `VOL-01`–`VOL-50`.
- `name` (string): Volunteer full name.
- `role` (string): `Stage Ops` | `Crowd Control` | `Tech Support` | `Hospitality` | `Security` | `Medical`.
- `assignedEventId` (string, FK → `events.id`): Primary assigned event.
- `shift` (string): Daily shift window (`Morning (08:00 - 16:00)` or `Evening (14:00 - 22:00)`).
- `status` (string): `Active` | `Standby` | `Break`.
- `phone` (string): Synthetic contact number.

### `budget.json`
Array of 6 budget category objects (`INITIAL_BUDGET_ITEMS`).
- `id` (string, PK): `B1`–`B6`.
- `category` (string): Budget line-item category.
- `allocated` (int): Allocated amount in INR (`>= 0`).
- `spent` (int): Spent amount in INR (`>= 0`).
- `status` (string): `On Track` | `Near Limit` | `Protected`.

### `sponsors.json`
Array of 3 sponsor objects (`INITIAL_SPONSORS`).
- `id` (string, PK): `S1`–`S3`.
- `name` (string): Sponsor name.
- `tier` (string): Sponsorship tier.
- `contribution` (int): Contribution amount in INR (`>= 0`).
- `status` (string): `Confirmed` | `Pending` | `Withdrawn`.

### `initial_logs.json`
Array of 3 audit log entries (`INITIAL_LOGS`).
- `id` (string, PK): `LOG-101`–`LOG-103`.
- `timestamp` (string): Display timestamp.
- `type` (string): Log category (`System`, `Completed`).
- `actor` (string): Component or role that recorded the log.
- `title` (string): Short summary.
- `description` (string): Detailed description.
- `impact` (string): Impact tag (e.g., `0 conflicts`, `Immutable`).

### `crisis_scenarios.json`
Array of 3 preset crisis prompts (`PRESET_CRISES`).
- `label` (string): Short scenario name.
- `prompt` (string): Natural-language crisis description.

### `demo_workshop_scenario.json`
Isolated synthetic scenario for demonstrating a 200-attendee workshop venue reassignment (`120` infeasible vs. `220` feasible) without altering the 30 original events or 10 original venues.
