# 🎬 FESTIVAL.AI — Screen Recording Video Script

A clean, step-by-step walkthrough with **what to click/show** and **one simple line to speak** for each section.

---

## 1. Home Page (`/`)
- **Show:** Scroll slowly through the hero statement, animated counters (`5,000` Students, `30` Events, `10` Venues, `50` Volunteers), and hover over a few 3D-flipping event cards.
- **Speak:** *"Welcome to FESTIVAL.AI—an AI-powered college festival command center managing 5,000 students, 30 events, 10 venues, and a ₹5 Lakh budget with zero guesswork."*

---

## 2. Organizer Dashboard — Overview
- **Show:** Click **Organizer View**. Point at the 4 KPI cards, the Event Pipeline, and the Decision Log.
- **Speak:** *"This is the Organizer Command Center, pulling live data directly from our FastAPI and SQLite database."*

---

## 3. Event Management
- **Show:** Click **Events (30)** in the sidebar. Search or filter, then change **E11 (GenAI Agents Workshop)** status to **Ongoing**.
- **Speak:** *"Here we manage all 30 events. Completed events are locked, and when I mark Event 11 as Ongoing, it updates the database immediately."*

---

## 4. Activity & Change Log (Verify E11)
- **Show:** Click **Activity & Log** in the sidebar. Point to the new entry at the top showing `E11` updated.
- **Speak:** *"Every change is automatically recorded in the Activity Log from the database, so we have a complete audit trail."*

---

## 5. Schedule Planner
- **Show:** Click **Schedule Planner** and switch between **Day 1**, **Day 2**, and **Day 3**.
- **Speak:** *"The Schedule Planner gives us a clash-free 3-day timeline across all campus venues."*

---

## 6. Venue Management
- **Show:** Click **Venues (10)** and point to capacities (`Main Auditorium: 1,500`, `Open Air Amphitheatre: 2,000`).
- **Speak:** *"We track all 10 indoor and outdoor venues with real-time capacity and operational status."*

---

## 7. Volunteer Management
- **Show:** Click **Volunteers (50)** and filter by a role (e.g., `Stage Ops` or `Tech Support`).
- **Speak:** *"All 50 student volunteers are allocated by role and shift without any double-booking."*

---

## 8. Budget & Finance
- **Show:** Click **Budget & Finance** and point to the ₹5,00,000 budget bars and confirmed sponsors.
- **Speak:** *"Our finance tracker enforces the ₹5 Lakh budget cap across every category and sponsor."*

---

## 9. AI Crisis Manager (Live Rescheduling)
- **Show:** Click **Crisis Manager**. Click **Venue Closure (Rain)** preset (or type: *"Heavy rain! Close Open Air Amphitheatre V2 and move EDM Night to Main Auditorium"*), then click **Analyze & Reschedule**.
- **Speak:** *"Now let's simulate a real crisis—rain closes our outdoor stage. Our AI understands the disruption, and the deterministic OR-Tools solver safely reschedules affected events without touching completed ones."*

---

## 10. Verify Crisis in Events & Activity Log
- **Show:** Click **Events (30)** → show **EDM Night (E09)** is now **Rescheduled** at **Main Auditorium (V1)**, then click **Activity & Log** to show the crisis explanation.
- **Speak:** *"As you can see, the updated venue and status are saved in the database and explained in the Activity Log."*

---

## 11. Student Portal (Live Sync)
- **Show:** Go back to **Home** → click **Student Events** → **Sign Up** (or **Login**) → browse **Discover Events** → click **Register** on an event → open **My Events** → open **Timetable** → open **Alerts**.
- **Speak:** *"Finally, students have their own protected portal backed by the same database—they can register for seats, see the latest approved timetable, and receive live rescheduling alerts."*
