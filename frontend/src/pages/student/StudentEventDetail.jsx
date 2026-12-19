import React from 'react';
import { ArrowLeft, MapPin, Clock, Users, CheckCircle2, Sparkles } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge } from '../../components/NeoUI';
import { getEventDescription } from '../../data/festivalData';

export default function StudentEventDetail({
  event,
  venue,
  isRegistered,
  onBack,
  onToggleRegister,
}) {
  if (!event) return null;

  const capacity = venue?.capacity || 200;
  const seatsLeft = Math.max(0, capacity - event.expectedAttendees - (isRegistered ? 1 : 0));
  const isCancelled = event.status === 'Cancelled';
  const isCompleted = event.status === 'Completed';

  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <NeoButton variant="white" size="sm" onClick={onBack}>
        <ArrowLeft className="w-4 h-4" />
        Back to All Events
      </NeoButton>

      <NeoCard className="p-6 sm:p-8 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <NeoBadge color="bg-[#FFE135]">{event.category}</NeoBadge>
            <NeoBadge color="bg-[#8B5CF6] text-white">{event.id}</NeoBadge>
          </div>
          <NeoBadge
            color={
              event.status === 'Rescheduled'
                ? 'bg-[#FF6B35] text-white'
                : isCancelled
                ? 'bg-[#FF5D8F] text-white'
                : isCompleted
                ? 'bg-[#34D399]'
                : 'bg-[#38BDF8]'
            }
          >
            {event.status}
          </NeoBadge>
        </div>

        <h1 className="font-display text-3xl sm:text-4xl font-bold leading-tight">{event.name}</h1>
        <p className="text-sm font-bold text-[#7C3AED] mt-2 flex items-center gap-1.5">
          <Sparkles className="w-4 h-4" />
          Hosted by {event.speaker}
        </p>

        <p className="mt-5 text-base font-medium text-[#111111]/85 leading-relaxed">
          {getEventDescription(event)}
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-6">
          <div className="p-4 rounded-xl bg-[#FAF8F2] border-2 border-[#111111]">
            <div className="text-xs font-extrabold uppercase text-[#111111]/60 flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-[#8B5CF6]" /> Timing
            </div>
            <div className="font-bold text-sm mt-1">{event.timeSlot}</div>
          </div>
          <div className="p-4 rounded-xl bg-[#FAF8F2] border-2 border-[#111111]">
            <div className="text-xs font-extrabold uppercase text-[#111111]/60 flex items-center gap-1.5">
              <MapPin className="w-3.5 h-3.5 text-[#FF6B35]" /> Venue
            </div>
            <div className="font-bold text-sm mt-1">
              {venue?.name} ({venue?.type})
            </div>
          </div>
          <div className="p-4 rounded-xl bg-[#FAF8F2] border-2 border-[#111111]">
            <div className="text-xs font-extrabold uppercase text-[#111111]/60 flex items-center gap-1.5">
              <Users className="w-3.5 h-3.5 text-[#10B981]" /> Availability
            </div>
            <div className="font-bold text-sm mt-1">
              {seatsLeft} / {capacity} seats left
            </div>
          </div>
        </div>

        <div className="mt-8 pt-6 border-t-2 border-[#111111]/15 flex flex-wrap items-center justify-between gap-4">
          <div className="text-xs font-bold text-[#111111]/70">
            Instant e-pass confirmation • Free with Student ID
          </div>

          {isRegistered ? (
            <NeoButton variant="danger" size="lg" onClick={() => onToggleRegister(event.id)}>
              <CheckCircle2 className="w-5 h-5" />
              Registered (Click to Cancel)
            </NeoButton>
          ) : (
            <NeoButton
              variant="primary"
              size="lg"
              disabled={isCancelled || isCompleted || seatsLeft === 0}
              onClick={() => onToggleRegister(event.id)}
            >
              {isCancelled
                ? 'Event Cancelled'
                : isCompleted
                ? 'Event Completed'
                : seatsLeft === 0
                ? 'Housefull'
                : 'Reserve My Seat'}
            </NeoButton>
          )}
        </div>
      </NeoCard>
    </div>
  );
}
