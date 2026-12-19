# PROMPTS.md — AI-Assisted Development Log

This document maintains a chronological, honest record of the prompts, decisions, and implementation stages for the **AI Festival Crisis Manager** hackathon project.

---

## Stage 1: Frontend Structure & Project Requirements

### Objective
Establish the project scope, constraints, and initial `frontend/` and `backend/` directory separation before writing application code.

### Prompt / Instructions Used
> *"We are building an AI-powered College Festival Management System that plans and manages a festival with 5,000 attendees, 50 volunteers, 10 venues, 30 events and an initial budget of ₹5 lakh... Use AI for understanding instructions and explaining decisions, while deterministic logic handles scheduling, optimization and constraint validation. For now, only understand the project requirements. Do not write code or start implementation."*

### Work Completed
- Separated project into `frontend/` and `backend/` directories.
- Scaffolded the `frontend/` folder structure (`public/`, `src/assets/`, `src/components/`, `src/data/`, `src/pages/`, `src/utils/`, `index.html`, `package.json`, `vite.config.js`).
- Defined the core architectural boundary: AI for natural-language understanding and decision explanations; deterministic logic for scheduling, optimization, and constraint validation.

### Key Design & Technical Decisions
- Kept `frontend/` and `backend/` decoupled from day one.
- Deferred all code implementation until requirements were confirmed.

---

## Stage 2: Frontend UI — Organizer Dashboard (Neo-Brutalist)

### Objective
Build a complete, interactive React + Vite Organizer Dashboard inside `frontend/` using a Neo-Brutalist design system and realistic mock data.

### Prompt / Instructions Used
> *"Now start developing the frontend UI using the existing `frontend/` structure. Use React + Vite and create a bold, colorful Neo-Brutalist design inspired by my Pinterest reference... Build a complete dashboard for managing a college festival with: Overview Dashboard, Event Management, Schedule Planner, Venue Management, Volunteer Management, Budget & Finance, Crisis Manager, Activity & Change Log... Work only inside `frontend/`. Do not touch or create anything inside `backend/`. Use mock data only."*

### Work Completed
- **Tooling & Dependencies:** Configured `frontend/package.json`, `frontend/vite.config.js`, and `frontend/index.html` with React 19, Vite 6, Tailwind CSS v4, and `lucide-react`.
- **Neo-Brutalist Design System:** Created `frontend/src/index.css` and `frontend/src/components/NeoUI.jsx` (`NeoCard`, `NeoButton`, `NeoBadge`, `StatCard`, `SectionHeader`) with vibrant purple (`#8B5CF6`), yellow (`#FFE135`), orange (`#FF6B35`), mint (`#34D399`), off-white (`#FAF8F2`), thick black borders, and sharp offset shadows.
- **Mock Festival Data:** Created `frontend/src/data/festivalData.js` representing 5,000 attendees, 30 events, 10 venues, 50 volunteers, ₹5,00,000 initial budget, sponsors, preset crisis scenarios, and change logs.
- **Layout & 8 Pages:**
  - `frontend/src/components/Layout.jsx` (Sidebar, TopNav, mobile drawer, remaining budget indicator).
  - `frontend/src/pages/OverviewDashboard.jsx`
  - `frontend/src/pages/EventManagement.jsx` (with locked `Completed` events).
  - `frontend/src/pages/SchedulePlanner.jsx` (Day 1–3 timeline).
  - `frontend/src/pages/VenueManagement.jsx` (Open/Closed venue toggles).
  - `frontend/src/pages/VolunteerManagement.jsx` (50 volunteers with role/search filters).
  - `frontend/src/pages/BudgetFinance.jsx` (₹5L budget breakdown & sponsors).
  - `frontend/src/pages/CrisisManager.jsx` (natural-language crisis input + preset simulations updating state).
  - `frontend/src/pages/ActivityLog.jsx` (chronological audit trail).
- **Verification:** Verified production build via `npm run build` in `frontend/`.

### Key Design & Technical Decisions
- Used client-side React state with mock data; no backend or API calls were implemented.
- Enforced immutability of `Completed` events in both `EventManagement` and `CrisisManager` state updates.
- **Correction/Note:** Initial sandboxed `npm install` timed out due to network restrictions; dependencies were installed with network access enabled, and `npm run build` passed.

---

## Stage 3: Student Portal UI

### Objective
Build a separate, student-facing event discovery and registration portal in `frontend/` using the same Neo-Brutalist design system and shared mock festival data.

### Prompt / Instructions Used
> *"Implement the Student Portal UI in the existing React frontend, following our Neo-Brutalist design (bold purple, yellow, orange, thick borders, strong typography and playful cards). Create a student-facing event discovery website with: Student Signup and Login pages, Dashboard displaying all 30 festival events, Search and category-based event filters, Individual event detail pages..., Event registration functionality with seat availability, 'My Events' page..., Notifications for event rescheduling and cancellations, Latest approved festival timetable... For now, work only on the frontend. Do not implement backend, APIs, database or real authentication."*

### Work Completed
- **Shared Data Extensions:** Added `STUDENT_NOTIFICATIONS` and `getEventDescription` to `frontend/src/data/festivalData.js`.
- **Student Auth:** Created `frontend/src/pages/student/StudentAuth.jsx` with Login, Sign Up, and a one-click demo login.
- **Student Layout:** Created `frontend/src/components/StudentLayout.jsx` with top navigation (`Discover Events`, `My Events`, `Timetable`, `Alerts`), unread notification badge, and a switcher to return to the Organizer Dashboard.
- **Student Pages:**
  - `frontend/src/pages/student/StudentEvents.jsx` (30 events, search, category filters, live seat availability, quick register).
  - `frontend/src/pages/student/StudentEventDetail.jsx` (description, speaker, venue, timing, capacity, seat reservation).
  - `frontend/src/pages/student/StudentMyEvents.jsx` (registered event passes with cancellation).
  - `frontend/src/pages/student/StudentTimetable.jsx` (Day 1–3 approved timetable).
  - `frontend/src/pages/student/StudentNotifications.jsx` (rescheduling/cancellation alerts with "Mark All Read").
- **Integration & Verification:** Wired `portalMode` (`organizer` / `student`) in `frontend/src/App.jsx` and verified with `npm run build`.

### Key Design & Technical Decisions
- Kept Student Portal components and layout separate from Organizer Dashboard while sharing `INITIAL_EVENTS` and `INITIAL_VENUES` state so organizer updates reflect in the student view.
- All authentication and seat registrations are mock client-side state only.
