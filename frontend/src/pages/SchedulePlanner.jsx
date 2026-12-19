import React, { useState } from 'react';
import { Clock, MapPin, Users, Lock } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../components/NeoUI';

const DAYS = ['Day 1', 'Day 2', 'Day 3'];

export default function SchedulePlanner({ events, venues }) {
  const [selectedDay, setSelectedDay] = useState('Day 1');

  const dayEvents = events.filter((e) => e.timeSlot.startsWith(selectedDay));

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Schedule Planner"
        subtitle="Master timeline across 3 festival days. Automatically adapts to venue closures and reschedules."
        action={
          <div className="flex gap-2">
            {DAYS.map((day) => (
              <button
                key={day}
                onClick={() => setSelectedDay(day)}
                className={`neo-btn px-4 py-2 rounded-xl text-sm ${
                  selectedDay === day
                    ? 'bg-[#8B5CF6] text-white'
                    : 'bg-white text-[#111111] hover:bg-[#FFE135]'
                }`}
              >
                {day}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {dayEvents.map((ev) => {
          const venue = venues.find((v) => v.id === ev.venueId);
          const isRescheduled = ev.status === 'Rescheduled';
          const isCancelled = ev.status === 'Cancelled';
          const isCompleted = ev.status === 'Completed';

          return (
            <NeoCard
              key={ev.id}
              interactive
              color={
                isCancelled
                  ? 'bg-[#FF5D8F]/15'
                  : isRescheduled
                  ? 'bg-[#FF6B35]/15'
                  : isCompleted
                  ? 'bg-[#34D399]/15'
                  : 'bg-white'
              }
              className="p-4 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2">
                  <span className="font-mono-num text-xs font-bold px-2.5 py-1 rounded-md bg-[#111111] text-white">
                    {ev.timeSlot.replace(`${selectedDay} • `, '')}
                  </span>
                  <NeoBadge
                    color={
                      isCompleted
                        ? 'bg-[#34D399]'
                        : isRescheduled
                        ? 'bg-[#FF6B35] text-white'
                        : isCancelled
                        ? 'bg-[#FF5D8F] text-white'
                        : ev.status === 'Ongoing'
                        ? 'bg-[#FFE135]'
                        : 'bg-[#38BDF8]'
                    }
                  >
                    {isCompleted && <Lock className="w-3 h-3" />}
                    {ev.status}
                  </NeoBadge>
                </div>

                <h3 className="font-display font-bold text-lg leading-snug mt-2">{ev.name}</h3>
                <p className="text-xs font-semibold text-[#111111]/70 mt-1">
                  Speaker/Host: {ev.speaker}
                </p>
              </div>

              <div className="mt-4 pt-3 border-t-2 border-[#111111]/15 flex items-center justify-between text-xs font-bold">
                <span className="flex items-center gap-1.5">
                  <MapPin className="w-3.5 h-3.5 text-[#8B5CF6]" />
                  {venue?.name}
                </span>
                <span className="flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-[#FF6B35]" />
                  {ev.volunteersCount} Vols
                </span>
              </div>
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
