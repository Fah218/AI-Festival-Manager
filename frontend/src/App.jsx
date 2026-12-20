import React, { useCallback, useEffect, useState } from 'react';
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
import { NeoButton, NeoCard } from './components/NeoUI';
import { fetchAllFestivalData, submitCrisisRequest, updateEventStatusRequest } from './api/client';
import { STUDENT_NOTIFICATIONS } from './data/festivalData';

export default function App() {
  const [portalMode, setPortalMode] = useState('home'); // 'home' | 'organizer' | 'student'
  const [activePage, setActivePage] = useState('overview');
  const [festival, setFestival] = useState(null);
  const [events, setEvents] = useState([]);
  const [venues, setVenues] = useState([]);
  const [volunteers, setVolunteers] = useState([]);
  const [budgetItems, setBudgetItems] = useState([]);
  const [sponsors, setSponsors] = useState([]);
  const [crises, setCrises] = useState([]);
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(null);
  const [actionNotice, setActionNotice] = useState(null);

  // Student Portal State (persisted in localStorage for session continuity)
  const [studentUser, setStudentUser] = useState(() => {
    try {
      const saved = localStorage.getItem('festival_student_user');
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [studentTab, setStudentTab] = useState('discover');
  const [selectedEventId, setSelectedEventId] = useState(null);
  const [registeredIds, setRegisteredIds] = useState(['E03', 'E09']);
  const [notifications, setNotifications] = useState(STUDENT_NOTIFICATIONS);

  const loadFestivalData = useCallback(async ({ silent = false } = {}) => {
    if (!silent) {
      setLoading(true);
    }
    setLoadError(null);
    try {
      const data = await fetchAllFestivalData();
      setFestival(data.festival);
      setEvents(data.events);
      setVenues(data.venues);
      setVolunteers(data.volunteers);
      setBudgetItems(data.budgetItems);
      setSponsors(data.sponsors);
      setCrises(data.crises);
      setLogs(data.logs);
    } catch (err) {
      setLoadError(err?.message || 'Unable to connect to Festival.AI backend.');
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    loadFestivalData();
  }, [loadFestivalData]);

  const remainingBudget = festival?.current_available_budget ?? null;
  const activeCrisesCount = crises.length;

  const handleUpdateEventStatus = async (eventId, newStatus) => {
    setActionNotice(null);
    const result = await updateEventStatusRequest(eventId, newStatus);
    await loadFestivalData({ silent: true });
    setActionNotice(result.message);
    return result;
  };

  const handleCloseVenueViaCrisis = async (venue) => {
    if (venue.status !== 'Open') {
      return null;
    }
    setActionNotice(null);
    const report = await submitCrisisRequest({
      crisis_type: 'VenueClosure',
      description: `Closed ${venue.name} (${venue.id}) from Venue Management`,
      affected_venue_ids: [venue.id],
    });
    await loadFestivalData({ silent: true });
    setActionNotice(
      `Closed ${venue.name} (${venue.id}). Updated schedule to v${report.new_version_number} (${report.events_moved.length} moved, ${report.events_cancelled.length} cancelled).`
    );
    return report;
  };

  const handleSubmitCrisis = async (payload) => {
    const report = await submitCrisisRequest(payload);
    await loadFestivalData({ silent: true });
    return report;
  };

  const renderPage = () => {
    if (loading) {
      return (
        <NeoCard className="p-8 text-center">
          <div className="font-display font-bold text-xl">Loading Festival.AI Backend Data...</div>
          <p className="text-sm font-semibold text-[#111111]/70 mt-2">
            Fetching festival, events, venues, volunteers, budget, sponsors, and logs.
          </p>
        </NeoCard>
      );
    }

    if (loadError) {
      return (
        <NeoCard className="p-8 bg-[#FF5D8F]/15">
          <div className="font-display font-bold text-xl text-[#111111]">
            Backend Connection Error
          </div>
          <p className="text-sm font-semibold text-[#111111]/80 mt-2">{loadError}</p>
          <div className="mt-4">
            <NeoButton variant="dark" size="sm" onClick={() => loadFestivalData()}>
              Retry Connection
            </NeoButton>
          </div>
        </NeoCard>
      );
    }

    switch (activePage) {
      case 'overview':
        return (
          <OverviewDashboard
            festival={festival}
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
        return <SchedulePlanner events={events} venues={venues} festival={festival} />;
      case 'venues':
        return (
          <VenueManagement
            venues={venues}
            events={events}
            onToggleVenue={handleCloseVenueViaCrisis}
          />
        );
      case 'volunteers':
        return <VolunteerManagement volunteers={volunteers} events={events} festival={festival} />;
      case 'budget':
        return <BudgetFinance festival={festival} budgetItems={budgetItems} sponsors={sponsors} />;
      case 'crisis':
        return (
          <CrisisManager
            events={events}
            venues={venues}
            sponsors={sponsors}
            festival={festival}
            onSubmitCrisis={handleSubmitCrisis}
          />
        );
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
          onLogin={(user) => {
            localStorage.setItem('festival_student_user', JSON.stringify(user));
            setStudentUser(user);
          }}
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
        onLogout={() => {
          localStorage.removeItem('festival_student_user');
          setStudentUser(null);
        }}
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
      setActivePage={(page) => {
        setActionNotice(null);
        setActivePage(page);
      }}
      remainingBudget={remainingBudget}
      activeCrisesCount={activeCrisesCount}
      onSwitchToStudent={() => setPortalMode('student')}
    >
      {actionNotice && (
        <NeoCard className="p-3 mb-4 bg-[#FFE135] flex items-center justify-between gap-3">
          <span className="text-xs font-bold text-[#111111]">{actionNotice}</span>
          <NeoButton size="sm" variant="white" onClick={() => setActionNotice(null)}>
            Dismiss
          </NeoButton>
        </NeoCard>
      )}
      {renderPage()}
    </Layout>
  );
}
