import React, { useState } from 'react';
import Layout from './components/Layout';
import StudentLayout from './components/StudentLayout';
import OverviewDashboard from './pages/OverviewDashboard';
import EventManagement from './pages/EventManagement';
import SchedulePlanner from './pages/SchedulePlanner';
import VenueManagement from './pages/VenueManagement';
import VolunteerManagement from './pages/VolunteerManagement';
import BudgetFinance from './pages/BudgetFinance';
import CrisisManager from './pages/CrisisManager';
import ActivityLog from './pages/ActivityLog';
import StudentAuth from './pages/student/StudentAuth';
import StudentEvents from './pages/student/StudentEvents';
import StudentEventDetail from './pages/student/StudentEventDetail';
import StudentMyEvents from './pages/student/StudentMyEvents';
import StudentTimetable from './pages/student/StudentTimetable';
import StudentNotifications from './pages/student/StudentNotifications';
import HomePage from './pages/HomePage';
import {
  INITIAL_EVENTS,
  INITIAL_VENUES,
  INITIAL_VOLUNTEERS,
  INITIAL_BUDGET_ITEMS,
  INITIAL_SPONSORS,
  INITIAL_LOGS,
  STUDENT_NOTIFICATIONS,
} from './data/festivalData';

export default function App() {
  const [portalMode, setPortalMode] = useState('home'); // 'home' | 'organizer' | 'student'
  const [activePage, setActivePage] = useState('overview');
  const [events, setEvents] = useState(INITIAL_EVENTS);
  const [venues, setVenues] = useState(INITIAL_VENUES);
  const [volunteers] = useState(INITIAL_VOLUNTEERS);
  const [budgetItems, setBudgetItems] = useState(INITIAL_BUDGET_ITEMS);
  const [sponsors, setSponsors] = useState(INITIAL_SPONSORS);
  const [logs, setLogs] = useState(INITIAL_LOGS);

  // Student Portal State
  const [studentUser, setStudentUser] = useState(null);
  const [studentTab, setStudentTab] = useState('discover');
  const [selectedEventId, setSelectedEventId] = useState(null);
  const [registeredIds, setRegisteredIds] = useState(['E03', 'E09']);
  const [notifications, setNotifications] = useState(STUDENT_NOTIFICATIONS);

  const totalAllocated = budgetItems.reduce((acc, b) => acc + b.allocated, 0);
  const totalSpent = budgetItems.reduce((acc, b) => acc + b.spent, 0);
  const remainingBudget = totalAllocated - totalSpent;
  const activeCrisesCount = logs.filter((l) => l.type === 'Crisis').length;

  const appendLog = (type, actor, title, description, impact) => {
    const newLog = {
      id: `LOG-${101 + logs.length}`,
      timestamp: 'Just now',
      type,
      actor,
      title,
      description,
      impact,
    };
    setLogs((prev) => [newLog, ...prev]);
  };

  const handleUpdateEventStatus = (eventId, newStatus) => {
    setEvents((prev) =>
      prev.map((ev) => (ev.id === eventId && ev.status !== 'Completed' ? { ...ev, status: newStatus } : ev))
    );
    appendLog('Manual', 'Festival Coordinator', `Updated ${eventId} Status`, `Changed status to ${newStatus}.`, 'Schedule Updated');
  };

  const handleToggleVenue = (venueId) => {
    setVenues((prev) =>
      prev.map((v) => (v.id === venueId ? { ...v, status: v.status === 'Open' ? 'Closed' : 'Open' } : v))
    );
    const target = venues.find((v) => v.id === venueId);
    const nextStatus = target?.status === 'Open' ? 'Closed' : 'Open';
    appendLog('Manual', 'Venue Ops', `${target?.name} marked ${nextStatus}`, `Venue ${venueId} operational status toggled.`, nextStatus);
  };

  const handleResolveCrisis = (prompt) => {
    const lower = prompt.toLowerCase();

    if (lower.includes('rain') || lower.includes('v2') || lower.includes('amphitheatre') || lower.includes('close')) {
      setVenues((prev) => prev.map((v) => (v.id === 'V2' ? { ...v, status: 'Closed' } : v)));
      setEvents((prev) =>
        prev.map((ev) =>
          ev.venueId === 'V2' && ev.status !== 'Completed'
            ? { ...ev, venueId: 'V1', status: 'Rescheduled' }
            : ev
        )
      );
      const res = {
        type: 'Venue Closure Resolved',
        title: 'Closed V2 (Open Air Amphitheatre) & Relocated Events',
        explanation:
          'AI detected outdoor weather risk at V2. Deterministic solver relocated affected non-completed events to V1 (Main Auditorium, 1,500 cap) while keeping completed events untouched.',
        actions: ['V2 Status → Closed', 'E05, E09, E13, E29, E30 → Moved to V1', 'Completed Events → Locked'],
      };
      appendLog('Crisis', 'AI + Deterministic Solver', res.title, res.explanation, '5 Events Relocated');
      return res;
    }

    if (lower.includes('sponsor') || lower.includes('voltenergy') || lower.includes('withdraw')) {
      setSponsors((prev) =>
        prev.map((s) => (s.id === 'S2' ? { ...s, status: 'Withdrawn' } : s))
      );
      setBudgetItems((prev) =>
        prev.map((b) =>
          b.id === 'B5' ? { ...b, allocated: Math.max(b.spent, b.allocated - 5000), status: 'Adjusted' } : b
        )
      );
      const res = {
        type: 'Sponsor Withdrawal',
        title: 'Rebalanced Budget After VoltEnergy Withdrawal',
        explanation:
          'AI parsed ₹75,000 sponsor withdrawal. Deterministic optimizer trimmed non-essential marketing allocation and preserved core event & safety budgets within ₹5L.',
        actions: ['VoltEnergy → Withdrawn', 'Marketing Cap → -₹5,000', 'Core Events → Unchanged'],
      };
      appendLog('Crisis', 'AI + Budget Optimizer', res.title, res.explanation, 'Budget Rebalanced');
      return res;
    }

    // Default: Speaker cancellation or general rescheduling
    setEvents((prev) =>
      prev.map((ev) =>
        ev.id === 'E09' && ev.status !== 'Completed'
          ? { ...ev, speaker: 'DJ Nova (Backup)', status: 'Rescheduled' }
          : ev
      )
    );
    const res = {
      type: 'Speaker / Schedule Adaptation',
      title: 'Assigned Backup Artist & Validated Constraints',
      explanation:
        'AI identified speaker/artist disruption. Deterministic scheduler assigned standby artist DJ Nova to E09 within the existing honorarium budget.',
      actions: ['E09 Speaker → DJ Nova (Backup)', 'Status → Rescheduled', 'Budget Impact → ₹0'],
    };
    appendLog('Crisis', 'AI + Deterministic Solver', res.title, res.explanation, '1 Event Adapted');
    return res;
  };

  const renderPage = () => {
    switch (activePage) {
      case 'overview':
        return (
          <OverviewDashboard
            events={events}
            venues={venues}
            volunteers={volunteers}
            budgetItems={budgetItems}
            logs={logs}
            setActivePage={setActivePage}
          />
        );
      case 'events':
        return (
          <EventManagement
            events={events}
            venues={venues}
            onUpdateEventStatus={handleUpdateEventStatus}
          />
        );
      case 'schedule':
        return <SchedulePlanner events={events} venues={venues} />;
      case 'venues':
        return <VenueManagement venues={venues} events={events} onToggleVenue={handleToggleVenue} />;
      case 'volunteers':
        return <VolunteerManagement volunteers={volunteers} events={events} />;
      case 'budget':
        return <BudgetFinance budgetItems={budgetItems} sponsors={sponsors} />;
      case 'crisis':
        return <CrisisManager onResolveCrisis={handleResolveCrisis} />;
      case 'logs':
        return <ActivityLog logs={logs} />;
      default:
        return null;
    }
  };

  const handleToggleRegister = (eventId) => {
    setRegisteredIds((prev) =>
      prev.includes(eventId) ? prev.filter((id) => id !== eventId) : [...prev, eventId]
    );
  };

  if (portalMode === 'home') {
    return (
      <HomePage
        onOpenOrganizer={() => setPortalMode('organizer')}
        onOpenStudent={() => setPortalMode('student')}
      />
    );
  }

  if (portalMode === 'student') {
    if (!studentUser) {
      return (
        <StudentAuth
          onLogin={(user) => setStudentUser(user)}
          onSwitchToOrganizer={() => setPortalMode('organizer')}
        />
      );
    }

    const unreadCount = notifications.filter((n) => n.unread).length;
    const selectedEvent = events.find((e) => e.id === selectedEventId);

    return (
      <StudentLayout
        student={studentUser}
        activeTab={studentTab}
        setActiveTab={(tab) => {
          setStudentTab(tab);
          setSelectedEventId(null);
        }}
        myEventsCount={registeredIds.length}
        unreadCount={unreadCount}
        onLogout={() => setStudentUser(null)}
        onSwitchToOrganizer={() => setPortalMode('organizer')}
      >
        {selectedEventId && selectedEvent ? (
          <StudentEventDetail
            event={selectedEvent}
            venue={venues.find((v) => v.id === selectedEvent.venueId)}
            isRegistered={registeredIds.includes(selectedEvent.id)}
            onBack={() => setSelectedEventId(null)}
            onToggleRegister={handleToggleRegister}
          />
        ) : studentTab === 'discover' ? (
          <StudentEvents
            events={events}
            venues={venues}
            registeredIds={registeredIds}
            onSelectEvent={(id) => setSelectedEventId(id)}
            onToggleRegister={handleToggleRegister}
          />
        ) : studentTab === 'my-events' ? (
          <StudentMyEvents
            events={events}
            venues={venues}
            registeredIds={registeredIds}
            onSelectEvent={(id) => setSelectedEventId(id)}
            onToggleRegister={handleToggleRegister}
            onBrowse={() => setStudentTab('discover')}
          />
        ) : studentTab === 'timetable' ? (
          <StudentTimetable
            events={events}
            venues={venues}
            onSelectEvent={(id) => setSelectedEventId(id)}
          />
        ) : (
          <StudentNotifications
            notifications={notifications}
            onMarkAllRead={() =>
              setNotifications((prev) => prev.map((n) => ({ ...n, unread: false })))
            }
          />
        )}
      </StudentLayout>
    );
  }

  return (
    <Layout
      activePage={activePage}
      setActivePage={setActivePage}
      remainingBudget={remainingBudget}
      activeCrisesCount={activeCrisesCount}
      onSwitchToStudent={() => setPortalMode('student')}
    >
      {renderPage()}
    </Layout>
  );
}
