import React from 'react';
import { Ticket, MapPin, Clock, Trash2, ArrowRight } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../../components/NeoUI';

export default function StudentMyEvents({
  events,
  venues,
  registeredIds,
  onSelectEvent,
  onToggleRegister,
  onBrowse,
}) {
  const myEvents = events.filter((e) => registeredIds.includes(e.id));

  return (
    <div className="space-y-6">
      <SectionHeader
        title="My Registered Events"
        subtitle={`You have ${myEvents.length} active festival pass${myEvents.length === 1 ? '' : 'es'}.`}
        action={
          <NeoButton variant="yellow" size="sm" onClick={onBrowse}>
            Browse More Events
          </NeoButton>
        }
      />

      {myEvents.length === 0 ? (
        <NeoCard className="p-10 text-center bg-white">
          <Ticket className="w-12 h-12 mx-auto text-[#8B5CF6] mb-3" />
          <h3 className="font-display text-xl font-bold">No Events Registered Yet</h3>
          <p className="text-sm font-medium text-[#111111]/70 mt-1 mb-5">
            Explore the 30 festival events and reserve your seats before they fill up!
          </p>
          <NeoButton variant="primary" onClick={onBrowse}>
            Discover Events <ArrowRight className="w-4 h-4" />
          </NeoButton>
        </NeoCard>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {myEvents.map((ev) => {
            const venue = venues.find((v) => v.id === ev.venueId);
            return (
              <NeoCard key={ev.id} interactive color="bg-[#FFE135]/25" className="p-5 flex flex-col justify-between">
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <NeoBadge color="bg-[#111111] text-white">PASS • {ev.id}</NeoBadge>
                    <NeoBadge color={ev.status === 'Rescheduled' ? 'bg-[#FF6B35] text-white' : 'bg-[#34D399]'}>
                      {ev.status}
                    </NeoBadge>
                  </div>
                  <h3
                    onClick={() => onSelectEvent(ev.id)}
                    className="font-display font-bold text-xl cursor-pointer hover:text-[#7C3AED]"
                  >
                    {ev.name}
                  </h3>
                  <div className="mt-3 space-y-1 text-xs font-bold text-[#111111]/80">
                    <div className="flex items-center gap-2">
                      <Clock className="w-3.5 h-3.5 text-[#8B5CF6]" /> {ev.timeSlot}
                    </div>
                    <div className="flex items-center gap-2">
                      <MapPin className="w-3.5 h-3.5 text-[#FF6B35]" /> {venue?.name}
                    </div>
                  </div>
                </div>

                <div className="mt-5 pt-3 border-t-2 border-[#111111]/15 flex items-center justify-between">
                  <NeoButton variant="white" size="sm" onClick={() => onSelectEvent(ev.id)}>
                    View Pass
                  </NeoButton>
                  <NeoButton variant="danger" size="sm" onClick={() => onToggleRegister(ev.id)}>
                    <Trash2 className="w-3.5 h-3.5" />
                    Cancel Seat
                  </NeoButton>
                </div>
              </NeoCard>
            );
          })}
        </div>
      )}
    </div>
  );
}
