import React, { useState } from 'react';
import { MapPin } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../../components/NeoUI';

const DAYS = ['Day 1', 'Day 2', 'Day 3'];

export default function StudentTimetable({ events, venues, onSelectEvent }) {
  const [day, setDay] = useState('Day 1');
  const dayEvents = events.filter((e) => e.timeSlot.startsWith(day));

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Latest Approved Timetable"
        subtitle="Live-synced with organizer updates. Rescheduled or relocated events are highlighted."
        action={
          <div className="flex gap-2">
            {DAYS.map((d) => (
              <button
                key={d}
                onClick={() => setDay(d)}
                className={`neo-btn px-4 py-2 rounded-xl text-sm ${
                  day === d ? 'bg-[#8B5CF6] text-white' : 'bg-white text-[#111111]'
                }`}
              >
                {d}
              </button>
            ))}
          </div>
        }
      />

      <div className="space-y-3">
        {dayEvents.map((ev) => {
          const venue = venues.find((v) => v.id === ev.venueId);
          return (
            <NeoCard
              key={ev.id}
              interactive
              onClick={() => onSelectEvent(ev.id)}
              className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            >
              <div className="flex items-center gap-4">
                <span className="font-mono-num text-xs font-bold px-3 py-1.5 rounded-lg bg-[#111111] text-white shrink-0">
                  {ev.timeSlot.replace(`${day} • `, '')}
                </span>
                <div>
                  <h4 className="font-display font-bold text-base">{ev.name}</h4>
                  <div className="text-xs font-semibold text-[#111111]/70 flex items-center gap-1.5 mt-0.5">
                    <MapPin className="w-3.5 h-3.5 text-[#FF6B35]" />
                    {venue?.name} • {ev.speaker}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <NeoBadge color="bg-[#FAF8F2]">{ev.category}</NeoBadge>
                <NeoBadge
                  color={
                    ev.status === 'Rescheduled'
                      ? 'bg-[#FF6B35] text-white'
                      : ev.status === 'Cancelled'
                      ? 'bg-[#FF5D8F] text-white'
                      : ev.status === 'Completed'
                      ? 'bg-[#34D399]'
                      : 'bg-[#FFE135]'
                  }
                >
                  {ev.status}
                </NeoBadge>
              </div>
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
