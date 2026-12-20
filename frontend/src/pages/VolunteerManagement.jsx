import React, { useState } from 'react';
import { Calendar, Clock, Search, Users } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../components/NeoUI';
import { formatEventDate } from '../api/client';

function assignmentBadgeColor(status) {
  if (status === 'Completed') return 'bg-[#34D399]';
  if (status === 'Cancelled') return 'bg-[#FF5D8F] text-white';
  if (status === 'Reassigned') return 'bg-[#FF6B35] text-white';
  return 'bg-[#38BDF8]';
}

export default function VolunteerManagement({ volunteers = [], events = [], festival = null }) {
  const [viewMode, setViewMode] = useState('volunteer'); // 'volunteer' | 'event'
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('All');

  const roles = ['All', 'Stage Ops', 'Crowd Control', 'Tech Support', 'Hospitality', 'Security', 'Medical'];

  const filteredVolunteers = volunteers.filter((v) => {
    const q = search.toLowerCase();
    const matchesSearch =
      v.name.toLowerCase().includes(q) ||
      v.id.toLowerCase().includes(q) ||
      (v.assignedEvents || []).some(
        (ae) =>
          ae.eventId.toLowerCase().includes(q) ||
          ae.eventName.toLowerCase().includes(q)
      );
    const matchesRole = roleFilter === 'All' || v.role === roleFilter;
    return matchesSearch && matchesRole;
  });

  const filteredEvents = events.filter((ev) => {
    const q = search.toLowerCase();
    const matchesSearch =
      ev.name.toLowerCase().includes(q) ||
      ev.id.toLowerCase().includes(q) ||
      (ev.assignedVolunteers || []).some(
        (av) =>
          av.volunteerId.toLowerCase().includes(q) ||
          av.volunteerName.toLowerCase().includes(q)
      );
    const matchesRole =
      roleFilter === 'All' ||
      (ev.assignedVolunteers || []).some((av) => av.assignedRole === roleFilter);
    return matchesSearch && matchesRole;
  });

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Volunteer Management"
        subtitle="50 student volunteers allocated across 30 events and 6 operational roles."
        action={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setViewMode('volunteer')}
              className={`neo-btn px-4 py-2 rounded-xl text-sm ${
                viewMode === 'volunteer'
                  ? 'bg-[#8B5CF6] text-white'
                  : 'bg-white text-[#111111] hover:bg-[#FFE135]'
              }`}
            >
              Volunteer-wise
            </button>
            <button
              type="button"
              onClick={() => setViewMode('event')}
              className={`neo-btn px-4 py-2 rounded-xl text-sm ${
                viewMode === 'event'
                  ? 'bg-[#8B5CF6] text-white'
                  : 'bg-white text-[#111111] hover:bg-[#FFE135]'
              }`}
            >
              Event-wise
            </button>
          </div>
        }
      />

      <NeoCard className="p-4 bg-[#8B5CF6]">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[#111111]" />
            <input
              type="text"
              placeholder={
                viewMode === 'volunteer'
                  ? 'Search volunteer or assigned event (ID/name)...'
                  : 'Search event or assigned volunteer (ID/name)...'
              }
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="neo-input w-full pl-10 pr-4 py-2 rounded-xl text-sm font-semibold"
            />
          </div>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="neo-input px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
          >
            {roles.map((r) => (
              <option key={r} value={r}>
                Role: {r}
              </option>
            ))}
          </select>
        </div>
      </NeoCard>

      {viewMode === 'volunteer' ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {filteredVolunteers.map((vol) => {
            const assignedEvents = vol.assignedEvents || [];
            const availabilities = vol.availabilities || [];
            return (
              <NeoCard key={vol.id} interactive className="p-4 flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono-num text-xs font-bold text-[#7C3AED]">{vol.id}</span>
                      <h3 className="font-display font-bold text-base">{vol.name}</h3>
                    </div>
                    <NeoBadge
                      color={
                        vol.status === 'Active'
                          ? 'bg-[#34D399]'
                          : vol.status === 'Standby'
                          ? 'bg-[#FFE135]'
                          : 'bg-[#FAF8F2]'
                      }
                    >
                      {vol.status}
                    </NeoBadge>
                  </div>

                  <div className="mt-3 space-y-1.5 text-xs font-semibold text-[#111111]/80">
                    <div>
                      Role: <span className="font-bold text-[#111111]">{vol.role}</span>
                    </div>
                    {vol.skills?.length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {vol.skills.map((skill) => (
                          <span
                            key={skill}
                            className="text-[11px] font-bold px-2 py-0.5 rounded bg-[#FAF8F2] border border-[#111111]"
                          >
                            {skill}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-3 pt-2.5 border-t-2 border-[#111111]/15">
                    <div className="text-[11px] font-bold uppercase tracking-wider text-[#111111]/70 mb-1 flex items-center gap-1">
                      <Clock className="w-3 h-3" /> Availability
                    </div>
                    {availabilities.length > 0 ? (
                      <div className="flex flex-wrap gap-1">
                        {availabilities.map((av, idx) => (
                          <span
                            key={`${av.dayNumber}-${idx}`}
                            className="text-[11px] font-semibold px-2 py-0.5 rounded bg-[#FAF8F2] border border-[#111111]/30"
                          >
                            {av.timeWindow}
                          </span>
                        ))}
                      </div>
                    ) : (
                      <div className="text-[11px] font-semibold text-[#111111]/60">
                        No shift windows recorded
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-3 pt-2.5 border-t-2 border-[#111111]/15">
                  <div className="text-[11px] font-bold uppercase tracking-wider text-[#111111]/70 mb-1.5">
                    Assigned Events ({assignedEvents.length})
                  </div>
                  {assignedEvents.length > 0 ? (
                    <div className="space-y-1.5">
                      {assignedEvents.map((ae) => (
                        <div
                          key={`${vol.id}-${ae.eventId}`}
                          className="p-2 rounded-lg bg-[#FAF8F2] border border-[#111111] text-xs"
                        >
                          <div className="flex items-center justify-between gap-1.5">
                            <span className="font-mono-num font-bold text-[#7C3AED]">
                              {ae.eventId}
                            </span>
                            <NeoBadge color={assignmentBadgeColor(ae.assignmentStatus)}>
                              {ae.assignmentStatus}
                            </NeoBadge>
                          </div>
                          <div className="font-bold text-[#111111] mt-0.5 leading-snug">
                            {ae.eventName}
                          </div>
                          <div className="text-[11px] font-semibold text-[#111111]/75 mt-0.5">
                            {ae.timeSlot}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs font-semibold text-[#111111]/60">
                      Standby — no active event assignments
                    </div>
                  )}
                </div>
              </NeoCard>
            );
          })}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filteredEvents.map((ev) => {
            const assignedList = ev.assignedVolunteers || [];
            const eventDate = formatEventDate(festival?.start_date, ev.dayNumber);
            return (
              <NeoCard key={ev.id} interactive className="p-4 flex flex-col justify-between">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="font-mono-num text-xs font-bold text-[#7C3AED]">{ev.id}</span>
                      <h3 className="font-display font-bold text-base leading-snug">{ev.name}</h3>
                    </div>
                    <NeoBadge
                      color={
                        ev.status === 'Completed'
                          ? 'bg-[#34D399]'
                          : ev.status === 'Cancelled'
                          ? 'bg-[#FF5D8F] text-white'
                          : ev.status === 'Ongoing'
                          ? 'bg-[#FFE135]'
                          : 'bg-[#38BDF8]'
                      }
                    >
                      {ev.status}
                    </NeoBadge>
                  </div>

                  <div className="mt-2 flex flex-wrap items-center gap-3 text-xs font-semibold text-[#111111]/80">
                    <span className="flex items-center gap-1">
                      <Calendar className="w-3.5 h-3.5 text-[#8B5CF6]" />
                      {eventDate ? `${eventDate} (Day ${ev.dayNumber})` : ev.timeSlot}
                    </span>
                    <span className="flex items-center gap-1">
                      <Clock className="w-3.5 h-3.5 text-[#8B5CF6]" />
                      {ev.timeRange}
                    </span>
                    <span className="flex items-center gap-1 font-bold text-[#111111]">
                      <Users className="w-3.5 h-3.5 text-[#FF6B35]" />
                      {ev.assignedVolunteerCount} / {ev.targetVolunteers} Assigned
                    </span>
                  </div>
                </div>

                <div className="mt-3 pt-2.5 border-t-2 border-[#111111]/15">
                  {assignedList.length > 0 ? (
                    <div className="space-y-1.5">
                      {assignedList.map((av) => (
                        <div
                          key={`${ev.id}-${av.volunteerId}`}
                          className="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-[#FAF8F2] border border-[#111111] text-xs"
                        >
                          <div className="min-w-0">
                            <span className="font-mono-num font-bold text-[#7C3AED] mr-1.5">
                              {av.volunteerId}
                            </span>
                            <span className="font-bold text-[#111111]">{av.volunteerName}</span>
                            <span className="text-[#111111]/70 font-semibold ml-1.5">
                              • {av.assignedRole}
                            </span>
                          </div>
                          <NeoBadge color={assignmentBadgeColor(av.assignmentStatus)}>
                            {av.assignmentStatus}
                          </NeoBadge>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-xs font-semibold text-[#111111]/60">
                      No volunteers currently assigned
                    </div>
                  )}
                </div>
              </NeoCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
