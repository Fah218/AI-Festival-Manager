# FESTIVAL.AI — AI Festival Crisis Manager

An AI-powered College Festival Management System that plans, monitors, and dynamically adapts a **3-day campus festival** with **5,000 attendees, 30 events, 10 venues, 50 volunteers, and a ₹5,00,000 (₹5 Lakh) budget**.

---

## 💡 The Idea & Problem
College festivals are chaotic—rain forces outdoor stages to close, speakers cancel last minute, and sponsors pull out. Manual rescheduling causes double-booked venues, budget overruns, and confused students.

## ⚡ Our Solution
**FESTIVAL.AI** separates **AI reasoning** from **deterministic execution**:
- **AI & Natural Language Layer:** Understands plain-English crisis reports (e.g., *"Heavy rain at Open Air Amphitheatre"*) and generates clear human-readable explanations.
- **Deterministic CP-SAT Solver (OR-Tools):** Validates venue capacities, volunteer shifts, time-slot clashes, and the ₹5 Lakh budget cap—never touching already `Completed` events.
- **Single Source of Truth (`festival.db`):** Both the **Organizer Dashboard** and **Student Portal** read and write to the same SQLite database via FastAPI.

---

## ✨ Key Features

### 🏠 Main Home Page (`/`)
- Neo-Brutalist landing page with animated counters, 3D-flipping event cards, horizontal event marquee, and an interactive 4-step AI Agent workflow.
- Direct entry to **Organizer View** and **Student Events**.

### 🛡️ Organizer Dashboard (8 Modules)
1. **Overview Dashboard:** Live KPIs (attendees, event pipeline, remaining budget, open venues) and recent decision logs.
2. **Event Management:** Search, filter, and manage all 30 events (`Completed` events are locked).
3. **Schedule Planner:** Day 1, Day 2, and Day 3 master timeline.
4. **Venue Management:** 10 campus venues with capacity, facilities, and Open/Closed status.
5. **Volunteer Management:** 50 student volunteers across 6 roles and shifts.
6. **Budget & Finance:** ₹5,00,000 budget tracking by category and sponsor contributions.
7. **AI Crisis Manager:** Submit natural-language disruptions or run preset simulations to reschedule safely.
8. **Activity & Change Log:** Complete audit trail explaining every schedule or budget change.

### 🎓 Student Portal (Protected by Login/Signup)
- **Student Auth:** Signup & Login backed by FastAPI + SQLite (`PBKDF2-HMAC-SHA256` password hashing).
- **Discover Events:** Browse all 30 live events with search, category filters, and real-time seat availability.
- **Event Details & Registration:** View descriptions, venue, timing, and reserve/cancel seats.
- **My Events:** View registered event passes.
- **Approved Timetable:** Live-synced Day 1–3 schedule.
- **Alerts & Notifications:** Real-time rescheduling and cancellation alerts with read/unread tracking.

---

## 🛠️ Tech Stack & Database
- **Frontend:** React 19, Vite 6, Tailwind CSS v4, Lucide Icons (Neo-Brutalist UI)
- **Backend:** Python, FastAPI, Pydantic v2, Google OR-Tools (CP-SAT)
- **Database:** SQLite (`backend/festival.db`) with SQLAlchemy 2.0 ORM

---

## 📁 Project Structure

```text
AI-Festival-Manager/
├── README.md
├── PROMPTS.md                        # Chronological AI-assisted development log
├── backend/
│   ├── festival.db                   # Shared SQLite database
│   ├── requirements.txt
│   └── app/
│       ├── main.py                   # FastAPI entry point & CORS
│       ├── api/
│       │   ├── deps.py               # DB session dependency
│       │   └── routes/               # auth, events, venues, volunteers, finance, crises, student, health
│       ├── db/                       # config, session, init_db, seed
│       ├── models/                   # SQLAlchemy 2.0 ORM models
│       ├── schemas/                  # Pydantic v2 schemas
│       └── services/                 # read_service, event_service, crisis_service, scheduler/
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx                   # Portal routing & state
        ├── index.css                 # Neo-Brutalist theme & animations
        ├── api/                      # client.js, auth.js, student.js
        ├── components/               # Layout.jsx, StudentLayout.jsx, NeoUI.jsx
        └── pages/
            ├── HomePage.jsx
            ├── OverviewDashboard.jsx
            ├── EventManagement.jsx
            ├── SchedulePlanner.jsx
            ├── VenueManagement.jsx
            ├── VolunteerManagement.jsx
            ├── BudgetFinance.jsx
            ├── CrisisManager.jsx
            ├── ActivityLog.jsx
            └── student/              # StudentAuth, StudentEvents, StudentEventDetail, StudentMyEvents, StudentTimetable, StudentNotifications
```

---

## 🚀 How to Run Locally

### 1. Start the Backend (FastAPI on `http://127.0.0.1:8000`)
```bash
cd backend
.venv/bin/uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Start the Frontend (React + Vite on `http://localhost:5173`)
```bash
cd frontend
npm run dev
```

### 3. Run Tests & Production Build
```bash
# Backend tests
cd backend && .venv/bin/python3 -m pytest -q

# Frontend production build
cd frontend && npm run build
```

---

## 📸 Screenshots

### 1. Main Home Page
![Main Home Page](screenshots/01-home-page.png)
*Neo-Brutalist landing page with live festival stats, portal entry cards (**Organizer View** & **Student Events**), and AI workflow.*

### 2. Student Signup & Login
![Student Auth](screenshots/02-student-auth.png)
*Protected student authentication backed by FastAPI and SQLite (`festival.db`).*

### 3. Student Event Discovery
![Student Events](screenshots/03-student-events.png)
*Browse all 30 live festival events with search, category filters, and real-time seat availability.*

### 4. Student My Events
![Student My Events](screenshots/04-student-my-events.png)
*Ticket-style passes for the student's registered events with instant seat cancellation.*

### 5. Student Approved Timetable
![Student Timetable](screenshots/05-student-timetable.png)
*Live-synced Day 1–3 timetable reflecting only organizer-approved schedule updates.*

### 6. Organizer Overview Dashboard
![Organizer Overview](screenshots/06-organizer-overview.png)
*Command center KPIs, event pipeline status, and recent decision logs.*

### 7. Organizer Event Management
![Organizer Events](screenshots/07-organizer-events.png)
*Full 30-event management table with locked `Completed` events.*

### 8. Organizer Schedule Planner
![Organizer Schedule](screenshots/08-organizer-schedule.png)
*Master 3-day schedule grid across all 10 campus venues.*

### 9. Organizer Venue Management
![Organizer Venues](screenshots/09-organizer-venues.png)
*10 campus venues with capacity, facilities, and Open/Closed operational controls.*

### 10. Organizer Budget & Finance
![Organizer Budget](screenshots/10-organizer-budget.png)
*₹5,00,000 (₹5 Lakh) budget breakdown by category and confirmed sponsor tracking.*

### 11. AI Crisis Manager
![AI Crisis Manager](screenshots/11-organizer-crisis.png)
*Natural-language crisis reporting backed by the deterministic OR-Tools CP-SAT solver.*
