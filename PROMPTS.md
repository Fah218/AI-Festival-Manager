# PROMPTS.md — AI-Assisted Development Log

This document maintains a chronological, honest record of the prompts, decisions, and implementation stages for the **AI Festival Crisis Manager** hackathon project.

---

## Stage 1: Frontend Structure & Project Requirements

### Objective
Establish the project scope, constraints, and initial `frontend/` and `backend/` directory separation before writing application code.

### Prompt / Instructions Used
> *"We are building an AI-powered College Festival Management System that plans and manages a festival with 5,000 attendees, 50 volunteers, 10 venues, 30 events and an initial budget of ₹5 lakh... Use AI for understanding instructions and explaining decisions, while deterministic logic handles scheduling, optimization and constraint validation. For now, only understand the project requirements. Do not write code or start implementation."*



### Key Design & Technical Decisions
- Kept `frontend/` and `backend/` decoupled from day one.
- Deferred all code implementation until requirements were confirmed.

---

## Stage 2: Frontend UI — Organizer Dashboard (Neo-Brutalist)

### Objective
Build a complete, interactive React + Vite Organizer Dashboard inside `frontend/` using a Neo-Brutalist design system and realistic mock data.

### Prompt / Instructions Used
> *"Now start developing the frontend UI using the existing `frontend/` structure. Use React + Vite and create a bold, colorful Neo-Brutalist design inspired by my Pinterest reference... Build a complete dashboard for managing a college festival with: Overview Dashboard, Event Management, Schedule Planner, Venue Management, Volunteer Management, Budget & Finance, Crisis Manager, Activity & Change Log... Work only inside `frontend/`. Do not touch or create anything inside `backend/`. Use mock data only."*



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



### Key Design & Technical Decisions
- Kept Student Portal components and layout separate from Organizer Dashboard while sharing `INITIAL_EVENTS` and `INITIAL_VENUES` state so organizer updates reflect in the student view.
- All authentication and seat registrations are mock client-side state only.

---

## Stage 4: Main Home Page (`/`) & Portal Connection

### Objective
Build a Neo-Brutalist landing page (`/`) that connects both the Organizer Dashboard and the Student Portal while preserving all existing functionality.

### Prompt / Instructions Used
> *"Build the Main Home Page & Connect Both Portals... Create an attractive, premium Neo-Brutalist landing page using our purple, yellow, orange and off-white theme. Include: Bold hero section..., Two prominent navigation cards/buttons: Organizer View and Student Events, Animated event cards, floating icons, colorful decorative elements and short festival quotes, Smooth scrolling, hover effects, card-flipping animations and scroll-triggered animations, A clean header with logo/navigation and a well-designed footer... Clicking Organizer View opens the existing Organizer Dashboard. Clicking Student Events opens the existing Student Portal. Students should see the existing login/signup UI before accessing their dashboard."*


## Stage 5: Interactive Home Page Storytelling Enhancement

### Objective
Upgrade the Main Home Page (`/`) into an interactive Neo-Brutalist storytelling experience with a light cream hero, prominent Festival Command statement, animated counters, AI Agent workflow, alternating scroll reveals, and horizontally scrolling event cards.

### Prompt / Instructions Used
> *"Expand the existing home page into a visually rich, professional Neo-Brutalist experience... Make this statement a prominent, highly visible hero element: '30 events, 10 venues, 50 volunteers, and 5,000 students — orchestrated with zero guesswork.' — Festival Command... Create a continuous storytelling section where scrolling reveals animated icons that evolve into information cards on alternating left and right sides... Show festival statistics through expanding cards and animated counters. Add horizontally scrolling event cards... Introduce an AI Agent visual... also below header there is yellow back remove it and apply some light color like cream color type."*



### Key Design & Technical Decisions
- Preserved all existing Organizer Dashboard and Student Portal routes and components without modification.


## Part 3: Backend Development Log (Prompts)

1. **Step 1 — Data Extraction & Seed Preparation:**
   > *"Extract the existing festival data (30 events, 10 venues, 50 volunteers, ₹5 Lakh budget, sponsors, and initial logs) into structured JSON seed files without changing any IDs, capacities, or assignments."*

2. **Step 2 — SQLite Database & SQLAlchemy 2.0 Models:**
   > *"Design and initialize the SQLite database () using SQLAlchemy 2.0 ORM models for festivals, events, venues, volunteers, budgets, sponsors, schedules, crises, and change logs."*

3. **Step 3 — FastAPI Read & Student Auth APIs:**
   > *"Build FastAPI endpoints to serve festival data, events, venues, volunteers, budget, sponsors, logs, and student signup/login with secure password hashing."*

4. **Step 4 — Deterministic CP-SAT Crisis Rescheduling Engine:**
   > *"Implement the Google OR-Tools CP-SAT scheduler to handle venue closures, speaker cancellations, and sponsor withdrawals while keeping completed events locked and staying within capacity and budget constraints."*
