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

---

## Stage 4: Main Home Page (`/`) & Portal Connection

### Objective
Build a Neo-Brutalist landing page (`/`) that connects both the Organizer Dashboard and the Student Portal while preserving all existing functionality.

### Prompt / Instructions Used
> *"Build the Main Home Page & Connect Both Portals... Create an attractive, premium Neo-Brutalist landing page using our purple, yellow, orange and off-white theme. Include: Bold hero section..., Two prominent navigation cards/buttons: Organizer View and Student Events, Animated event cards, floating icons, colorful decorative elements and short festival quotes, Smooth scrolling, hover effects, card-flipping animations and scroll-triggered animations, A clean header with logo/navigation and a well-designed footer... Clicking Organizer View opens the existing Organizer Dashboard. Clicking Student Events opens the existing Student Portal. Students should see the existing login/signup UI before accessing their dashboard."*

### Work Completed
- **Animations & 3D Flip Cards:** Added `floatSlow`, `floatReverse`, `.flip-card` 3D hover-flip styles, and `.reveal-section` scroll-triggered transitions to `frontend/src/index.css`.
- **Main Home Page:** Created `frontend/src/pages/HomePage.jsx` with sticky header, hero section with floating icons, **Organizer View** & **Student Events** portal cards, 6 interactive 3D-flipping featured event cards, festival quotes, and footer.
- **Routing & Connection:** Updated `frontend/src/App.jsx` so `portalMode` defaults to `'home'`, routing **Organizer View** to `Layout` and **Student Events** to `StudentAuth` -> `StudentLayout`.
- **Verification:** Ran `npm run build` in `frontend/` — succeeded with 0 errors.

### Key Design & Technical Decisions
- Preserved both existing portals untouched and reused `NeoCard`, `NeoButton`, `NeoBadge`, and `festivalData.js`.
- Used IntersectionObserver for lightweight scroll-triggered reveal animations without external animation libraries.

---

## Stage 5: Interactive Home Page Storytelling Enhancement

### Objective
Upgrade the Main Home Page (`/`) into an interactive Neo-Brutalist storytelling experience with a light cream hero, prominent Festival Command statement, animated counters, AI Agent workflow, alternating scroll reveals, and horizontally scrolling event cards.

### Prompt / Instructions Used
> *"Expand the existing home page into a visually rich, professional Neo-Brutalist experience... Make this statement a prominent, highly visible hero element: '30 events, 10 venues, 50 volunteers, and 5,000 students — orchestrated with zero guesswork.' — Festival Command... Create a continuous storytelling section where scrolling reveals animated icons that evolve into information cards on alternating left and right sides... Show festival statistics through expanding cards and animated counters. Add horizontally scrolling event cards... Introduce an AI Agent visual... also below header there is yellow back remove it and apply some light color like cream color type."*

### Work Completed
- **CSS Animations:** Added `marqueeScroll`, `dashFlow` SVG connector animation, and `reveal-left` / `reveal-right` scroll transitions in `frontend/src/index.css`.
- **Enhanced Home Page (`frontend/src/pages/HomePage.jsx`):**
  - Replaced the yellow hero background with light cream (`#FAF8F2`) and featured the Festival Command quote prominently.
  - Added `AnimatedCounter` cards for 5,000 Students, 30 Events, 10 Venues, and 50 Volunteers.
  - Built an interactive 4-step AI Agent workflow (`Analysing Crisis → Checking Resources → Adjusting Schedules → Applying Approved Changes`) with animated dashed SVG connectors.
  - Added alternating left/right scroll-triggered storytelling cards for Event Planning, Resource Allocation, and AI Crisis Management.
  - Added a horizontally scrolling event marquee with hover-pause alongside the 3D-flipping event cards.
- **Verification:** Ran `npm run build` in `frontend/` — succeeded with 0 errors.

### Key Design & Technical Decisions
- Preserved all existing Organizer Dashboard and Student Portal routes and components without modification.

---

## Stage 6: Navigation & Student Auth Flow Update

### Objective
Enforce protected student dashboard routing with persistent login state while keeping Organizer View directly accessible without authentication.

### Prompt / Instructions Used
> *"Update the frontend navigation and authentication flow: 1. When users click Student Events on the home page, redirect them to Student Signup/Login. After successful login, open the Student Dashboard. Existing logged-in students should go directly to their dashboard. 2. When users click Organizer View, open the existing Organizer Dashboard directly without any login or signup. 3. Keep student and organizer interfaces separate. 4. Protect student dashboard routes from unauthenticated access. 5. Do not add organizer authentication or modify the existing dashboard designs. 6. Update PROMPTS.md with the actual changes."*

### Work Completed
- **Persistent Student Session (`frontend/src/App.jsx`):** Persisted `studentUser` in `localStorage` (`festival_student_user`) so returning logged-in students go directly to `StudentLayout`, while unauthenticated users are gated at `StudentAuth`.
- **Direct Organizer Access:** Clicking **Organizer View** opens `Layout` directly with no login/signup.
- **Verification:** Ran `npm run build` in `frontend/` — succeeded with 0 errors.

### Key Design & Technical Decisions
- Kept existing `StudentAuth`, `StudentLayout`, and `Layout` designs untouched.
- Ready to swap `localStorage` mock auth with FastAPI student auth endpoints in the API integration phase.

---

## Stage 7: Student Signup & Login Integration (FastAPI + SQLite)

### Objective
Connect the React Student Signup/Login UI to FastAPI endpoints backed by the existing SQLite database (`backend/festival.db`) with secure password hashing.

### Prompt / Instructions Used
> *"Task: Connect Student Signup and Login to FastAPI + SQLite... Confirm the signup and login API endpoints and request/response formats. Use the existing SQLite database (`festival.db`). Ensure student passwords are securely hashed. Support student accounts only; organizer access remains direct without authentication... Create a reusable authentication API service. Connect signup and login forms to the actual FastAPI endpoints."*

### Work Completed
- **Backend (`backend/`):**
  - Added `Student` SQLAlchemy 2.0 model in `backend/app/models/student.py` and exported it in `backend/app/models/__init__.py`.
  - Added Pydantic v2 schemas in `backend/app/schemas/auth.py` (`StudentSignupRequest`, `StudentLoginRequest`, `StudentAuthResponse`).
  - Added `POST /api/auth/signup` and `POST /api/auth/login` in `backend/app/api/routes/auth.py` using PBKDF2-HMAC-SHA256 password hashing with random 16-byte salts, duplicate email detection (`409 Conflict`), and invalid credential handling (`401 Unauthorized`).
  - Registered `auth_router` in `backend/app/api/routes/__init__.py`.
- **Frontend (`frontend/`):**
  - Created reusable `frontend/src/api/auth.js` (`signupStudent`, `loginStudent`).
  - Connected `frontend/src/pages/student/StudentAuth.jsx` to the FastAPI endpoints with loading states and error banners.
- **Verification:**
  - `cd frontend && npm run build` succeeded with 0 errors.
  - Backend runtime/SQLite test could not run in this shell because `sqlalchemy`/`fastapi` are not installed in the system `python3` environment; end-to-end verification should be run in the backend's Python environment.

---

## Stage 8: Backend `.venv` Dependency & Startup Fix

### Objective
Install missing Python dependencies inside `backend/.venv` and verify `uvicorn app.main:app --reload` and SQLite student authentication.

### Prompt / Instructions Used
> *"Fix the backend dependency/environment issue. Inspect `README.md`, all Python imports, and project configuration. Identify and install the correct dependencies inside the existing `.venv`. Fix any compatibility issues without changing existing business logic or my friend's code. Verify that `uvicorn app.main:app --reload` starts successfully. Update `PROMPTS.md` with this task."*

### Work Completed
- **Installed Dependencies (`backend/.venv`):** Installed `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `pydantic`, `python-dotenv`, and `httpx` into `backend/.venv`.
- **Database & Auth Verification:** Ran `init_db()` and verified `POST /api/auth/signup` (`201`), duplicate email (`409`), invalid password (`401`), valid login (`200`), and SQLite persistence with hashed passwords in `backend/festival.db`.
