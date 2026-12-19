import React, { useState } from 'react';
import { Search, MapPin, Clock, Users, ArrowRight, CheckCircle2 } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../../components/NeoUI';

export default function StudentEvents({
  events,
  venues,
  registeredIds,
  onSelectEvent,
  onToggleRegister,
}) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');

  const categories = ['All', 'Tech', 'Cultural', 'Workshop', 'Keynote', 'Gaming', 'Sports'];

  const filtered = events.filter((ev) => {
    const matchesSearch =
      ev.name.toLowerCase().includes(search.toLowerCase()) ||
      ev.speaker.toLowerCase().includes(search.toLowerCase());
    const matchesCat = category === 'All' || ev.category === category;
    return matchesSearch && matchesCat;
  });

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Discover Festival Events (30)"
        subtitle="Browse all 30 events across 3 days, check live seat availability, and reserve your spot."
      />

      {/* Search & Category Filters */}
      <NeoCard className="p-4 bg-[#8B5CF6]">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[#111111]" />
            <input
              type="text"
              placeholder="Search events, speakers, or topics..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="neo-input w-full pl-10 pr-4 py-2.5 rounded-xl text-sm font-semibold"
            />
          </div>
          <div className="flex flex-wrap gap-1.5">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => setCategory(cat)}
                className={`neo-btn px-3 py-2 rounded-xl text-xs ${
                  category === cat ? 'bg-[#FFE135] text-[#111111]' : 'bg-white text-[#111111]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
        </div>
      </NeoCard>

      {/* Events Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {filtered.map((ev) => {
          const venue = venues.find((v) => v.id === ev.venueId);
          const isRegistered = registeredIds.includes(ev.id);
          const isCancelled = ev.status === 'Cancelled';
          const isCompleted = ev.status === 'Completed';
          const capacity = venue?.capacity || 200;
          const seatsLeft = Math.max(0, capacity - ev.expectedAttendees - (isRegistered ? 1 : 0));

          return (
            <NeoCard
              key={ev.id}
              interactive
              color={isCancelled ? 'bg-[#FF5D8F]/10' : 'bg-white'}
              className="p-5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-2.5">
                  <NeoBadge color="bg-[#FFE135]">{ev.category}</NeoBadge>
                  <NeoBadge
                    color={
                      ev.status === 'Rescheduled'
                        ? 'bg-[#FF6B35] text-white'
                        : isCancelled
                        ? 'bg-[#FF5D8F] text-white'
                        : isCompleted
                        ? 'bg-[#34D399]'
                        : 'bg-[#FAF8F2]'
                    }
                  >
                    {ev.status}
                  </NeoBadge>
                </div>

                <h3
                  onClick={() => onSelectEvent(ev.id)}
                  className="font-display font-bold text-xl leading-snug hover:text-[#7C3AED] cursor-pointer"
                >
                  {ev.name}
                </h3>
                <p className="text-xs font-semibold text-[#111111]/70 mt-1">By {ev.speaker}</p>

                <div className="mt-4 space-y-1.5 text-xs font-bold text-[#111111]/80">
                  <div className="flex items-center gap-2">
                    <Clock className="w-3.5 h-3.5 text-[#8B5CF6]" />
                    <span>{ev.timeSlot}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <MapPin className="w-3.5 h-3.5 text-[#FF6B35]" />
                    <span>{venue?.name}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Users className="w-3.5 h-3.5 text-[#10B981]" />
                    <span>{seatsLeft} seats available</span>
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-3 border-t-2 border-[#111111]/15 flex items-center justify-between gap-2">
                <NeoButton variant="white" size="sm" onClick={() => onSelectEvent(ev.id)}>
                  Details <ArrowRight className="w-3.5 h-3.5" />
                </NeoButton>

                {isRegistered ? (
                  <NeoButton variant="mint" size="sm" onClick={() => onToggleRegister(ev.id)}>
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Registered
                  </NeoButton>
                ) : (
                  <NeoButton
                    variant="primary"
                    size="sm"
                    disabled={isCancelled || isCompleted || seatsLeft === 0}
                    onClick={() => onToggleRegister(ev.id)}
                  >
                    {isCancelled ? 'Cancelled' : isCompleted ? 'Ended' : 'Register'}
                  </NeoButton>
                )}
              </div>
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
