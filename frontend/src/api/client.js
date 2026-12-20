const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'
).replace(/\/+$/, '');

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
  }
}

async function requestJson(path, options = {}) {
  const url = `${API_BASE_URL}${path}`;
  let response;
  try {
    response = await fetch(url, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
    });
  } catch (err) {
    throw new ApiError(
      `Unable to reach Festival.AI backend at ${API_BASE_URL}. (${err?.message || 'Network error'})`,
      0
    );
  }

  let payload = null;
  const contentType = response.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    payload = await response.json();
  }

  if (!response.ok) {
    const message =
      payload?.detail ||
      payload?.diagnostics ||
      `Request failed with status ${response.status}`;
    throw new ApiError(message, response.status, payload);
  }

  return payload;
}

export function formatTime24To12(timeStr) {
  if (!timeStr) return 'TBD';
  const [hStr, mStr] = timeStr.split(':');
  const h = Number(hStr);
  const m = Number(mStr);
  if (Number.isNaN(h) || Number.isNaN(m)) return timeStr;
  const period = h >= 12 ? 'PM' : 'AM';
  const hour12 = h % 12 === 0 ? 12 : h % 12;
  return `${String(hour12).padStart(2, '0')}:${String(m).padStart(2, '0')} ${period}`;
}

export function formatEventDate(startDateStr, dayNumber) {
  if (!startDateStr || !dayNumber) return null;
  const parts = startDateStr.split('-').map(Number);
  if (parts.length !== 3 || parts.some(Number.isNaN)) return null;
  const dt = new Date(Date.UTC(parts[0], parts[1] - 1, parts[2] + (dayNumber - 1)));
  return dt.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'UTC',
  });
}

export function normalizeEvent(ev) {
  const dayLabel = ev.day_number ? `Day ${ev.day_number}` : 'Unscheduled';
  const timeLabel = ev.start_time ? formatTime24To12(ev.start_time) : 'TBD';
  const endTimeLabel = ev.end_time ? formatTime24To12(ev.end_time) : null;
  const assignedVolunteers = Array.isArray(ev.assigned_volunteers)
    ? ev.assigned_volunteers.map((a) => ({
        volunteerId: a.volunteer_id,
        volunteerName: a.volunteer_name,
        assignedRole: a.assigned_role,
        assignmentStatus: a.assignment_status,
      }))
    : [];
  const assignedVolunteerCount = Number(
    ev.assigned_volunteer_count ??
      assignedVolunteers.filter((a) => a.assignmentStatus !== 'Cancelled').length
  );
  return {
    id: ev.id,
    festivalId: ev.festival_id,
    name: ev.name,
    category: ev.category,
    speaker: ev.speaker,
    venueId: ev.venue_id || null,
    dayNumber: ev.day_number || null,
    startTime: ev.start_time || null,
    endTime: ev.end_time || null,
    timeSlot: ev.day_number ? `${dayLabel} • ${timeLabel}` : 'Unscheduled',
    timeRange: ev.start_time && endTimeLabel ? `${timeLabel} - ${endTimeLabel}` : timeLabel,
    status: ev.status || 'Scheduled',
    expectedAttendees: Number(ev.expected_attendees ?? 0),
    budget: Number(ev.original_budget ?? 0),
    volunteersCount: assignedVolunteerCount,
    assignedVolunteerCount,
    targetVolunteers: Number(ev.target_volunteers ?? 0),
    assignedVolunteers,
    minVolunteers: ev.min_volunteers ?? null,
    durationMinutes: ev.duration_minutes ?? null,
    priority: ev.priority ?? null,
    requiredFacilities: Array.isArray(ev.required_facilities) ? ev.required_facilities : [],
  };
}

export function normalizeVenue(v) {
  return {
    id: v.id,
    festivalId: v.festival_id,
    name: v.name,
    type: v.venue_type,
    capacity: Number(v.capacity ?? 0),
    status: v.status,
    floor: v.floor,
    facilities: Array.isArray(v.facilities) ? v.facilities : [],
    operatingCost: v.operating_cost !== null && v.operating_cost !== undefined ? Number(v.operating_cost) : null,
  };
}

export function normalizeVolunteer(vol) {
  return {
    id: vol.id,
    festivalId: vol.festival_id,
    name: vol.name,
    role: vol.role,
    skills: Array.isArray(vol.skills) ? vol.skills : [],
    status: vol.status,
    assignedEvents: Array.isArray(vol.assigned_events)
      ? vol.assigned_events.map((a) => {
          const dayLabel = a.day_number ? `Day ${a.day_number}` : 'Unscheduled';
          const startLabel = a.start_time ? formatTime24To12(a.start_time) : 'TBD';
          const endLabel = a.end_time ? formatTime24To12(a.end_time) : null;
          return {
            eventId: a.event_id,
            eventName: a.event_name,
            dayNumber: a.day_number ?? null,
            startTime: a.start_time ?? null,
            endTime: a.end_time ?? null,
            timeSlot: a.day_number
              ? `${dayLabel} • ${startLabel}${endLabel ? ` - ${endLabel}` : ''}`
              : 'Unscheduled',
            venueId: a.venue_id ?? null,
            assignedRole: a.assigned_role,
            assignmentStatus: a.assignment_status,
          };
        })
      : [],
    availabilities: Array.isArray(vol.availabilities)
      ? vol.availabilities.map((av) => ({
          dayNumber: av.day_number,
          startTime: av.start_time,
          endTime: av.end_time,
          timeWindow: `Day ${av.day_number}: ${formatTime24To12(av.start_time)} - ${formatTime24To12(av.end_time)}`,
          availabilityStatus: av.availability_status,
        }))
      : [],
  };
}

export function normalizeBudgetCategory(b) {
  return {
    id: b.id,
    festivalId: b.festival_id,
    category: b.category,
    allocated: Number(b.allocated ?? 0),
    spent: Number(b.actual_spent ?? 0),
    status: b.status,
  };
}

export function normalizeSponsor(s) {
  return {
    id: s.id,
    festivalId: s.festival_id,
    name: s.name,
    tier: s.tier,
    contribution: Number(s.contribution ?? 0),
    status: s.status,
  };
}

function mapLogType(changeType, log) {
  if (!changeType) return 'System';
  if (
    changeType.includes('Crisis') ||
    changeType === 'VenueClosure' ||
    changeType === 'SpeakerCancellation' ||
    changeType === 'SponsorWithdrawal' ||
    changeType === 'BudgetReduction' ||
    changeType === 'EventRescheduled' ||
    (changeType === 'EventCancelled' && log?.crisis_id != null)
  ) {
    return 'Crisis';
  }
  if (changeType === 'Completed') {
    return 'Completed';
  }
  if (
    changeType === 'EventStatusUpdated' ||
    (changeType === 'EventCancelled' && log?.crisis_id == null)
  ) {
    return 'Manual';
  }
  if (changeType === 'System') {
    return 'System';
  }
  return 'System';
}

export function normalizeLog(log) {
  const created = log.created_at ? new Date(log.created_at).toLocaleString('en-IN') : '';
  const prevState = log.previous_state || null;
  const newState = log.new_state || null;
  const titleFromState = newState?.title;
  const actorFromState = newState?.actor || 'Festival.AI Backend';
  const impactFromState =
    newState?.impact ||
    (log.schedule_version_id ? `Schedule v${log.schedule_version_id}` : log.change_type);

  return {
    id: `LOG-${log.id}`,
    timestamp: created,
    type: mapLogType(log.change_type, log),
    changeType: log.change_type,
    actor: actorFromState,
    title: titleFromState || `${log.change_type}${log.event_id ? ` (${log.event_id})` : ''}`,
    description: log.reason,
    impact: impactFromState,
    eventId: log.event_id || newState?.event_id || null,
    crisisId: log.crisis_id || null,
    scheduleVersionId: log.schedule_version_id || null,
    previousState: prevState,
    newState: newState,
  };
}

export async function fetchAllFestivalData() {
  const [health, festival, events, venues, volunteers, budget, sponsors, crises, logs] =
    await Promise.all([
      requestJson('/api/health'),
      requestJson('/api/festival'),
      requestJson('/api/events'),
      requestJson('/api/venues'),
      requestJson('/api/volunteers'),
      requestJson('/api/budget'),
      requestJson('/api/sponsors'),
      requestJson('/api/crises'),
      requestJson('/api/logs'),
    ]);

  return {
    health,
    festival: {
      ...festival,
      initial_budget: Number(festival.initial_budget ?? 0),
      current_available_budget: Number(
        festival.current_available_budget ?? festival.initial_budget ?? 0
      ),
    },
    events: events.map(normalizeEvent),
    venues: venues.map(normalizeVenue),
    volunteers: volunteers.map(normalizeVolunteer),
    budgetItems: budget.map(normalizeBudgetCategory),
    sponsors: sponsors.map(normalizeSponsor),
    crises,
    logs: logs.map(normalizeLog),
  };
}

export async function submitCrisisRequest(payload) {
  return requestJson('/api/crises', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateEventStatusRequest(eventId, status, reason = null) {
  return requestJson(`/api/events/${encodeURIComponent(eventId)}/status`, {
    method: 'PATCH',
    body: JSON.stringify({ status, ...(reason ? { reason } : {}) }),
  });
}
