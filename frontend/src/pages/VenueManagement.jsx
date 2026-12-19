import React, { useState } from 'react';
import { Users, CheckCircle2, XCircle, AlertTriangle } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../components/NeoUI';

export default function VenueManagement({ venues, events, onToggleVenue }) {
  const [confirmVenue, setConfirmVenue] = useState(null);
  const [closingVenueId, setClosingVenueId] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  const handleConfirmClose = async () => {
    if (!confirmVenue || closingVenueId) return;
    const target = confirmVenue;
    setClosingVenueId(target.id);
    setErrorMsg(null);
    try {
      await onToggleVenue(target);
      setConfirmVenue(null);
    } catch (err) {
      setErrorMsg(err?.message || `Failed to close ${target.name} (${target.id}).`);
    } finally {
      setClosingVenueId(null);
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Venue Management"
        subtitle="10 campus venues with real-time capacity, indoor/outdoor status, and operational controls."
      />

      {confirmVenue && (
        <NeoCard className="p-4 bg-[#FFE135] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-start gap-2.5 text-xs font-bold text-[#111111]">
            <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
            <div>
              <div className="text-sm font-extrabold">
                Confirm Permanent Venue Closure: {confirmVenue.id} • {confirmVenue.name}
              </div>
              <p className="mt-0.5 font-semibold text-[#111111]/85">
                This will permanently mark the venue Closed in the database, trigger a VenueClosure crisis re-optimization, and create a new schedule version.
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 shrink-0">
            <NeoButton
              size="sm"
              variant="white"
              disabled={closingVenueId !== null}
              onClick={() => setConfirmVenue(null)}
            >
              Cancel
            </NeoButton>
            <NeoButton
              size="sm"
              variant="danger"
              disabled={closingVenueId !== null}
              onClick={handleConfirmClose}
            >
              {closingVenueId === confirmVenue.id ? 'Closing...' : 'Confirm Closure'}
            </NeoButton>
          </div>
        </NeoCard>
      )}

      {errorMsg && (
        <NeoCard className="p-3 bg-[#FF5D8F] text-white flex items-center justify-between gap-3">
          <span className="text-xs font-bold">{errorMsg}</span>
          <NeoButton size="sm" variant="white" onClick={() => setErrorMsg(null)}>
            Dismiss
          </NeoButton>
        </NeoCard>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
        {venues.map((venue) => {
          const isOpen = venue.status === 'Open';
          const isClosing = closingVenueId === venue.id;
          const assignedCount = events.filter(
            (e) => e.venueId === venue.id && e.status !== 'Cancelled'
          ).length;

          return (
            <NeoCard
              key={venue.id}
              interactive
              color={isOpen ? 'bg-white' : 'bg-[#FF5D8F]/15'}
              className="p-5 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-mono-num text-xs font-bold text-[#8B5CF6]">
                      {venue.id} • {venue.floor}
                    </span>
                    <h3 className="font-display font-bold text-xl mt-0.5">{venue.name}</h3>
                  </div>
                  <NeoBadge color={isOpen ? 'bg-[#34D399]' : 'bg-[#FF5D8F] text-white'}>
                    {isOpen ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                    {venue.status}
                  </NeoBadge>
                </div>

                <div className="mt-3 flex items-center gap-3 text-xs font-bold">
                  <span className="px-2.5 py-1 rounded-lg bg-[#FAF8F2] border-2 border-[#111111]">
                    {venue.type}
                  </span>
                  <span className="flex items-center gap-1">
                    <Users className="w-4 h-4" />
                    Cap: {venue.capacity.toLocaleString('en-IN')}
                  </span>
                  <span className="text-[#7C3AED]">{assignedCount} Events</span>
                </div>

                <div className="mt-4 flex flex-wrap gap-1.5">
                  {venue.facilities.map((fac) => (
                    <span
                      key={fac}
                      className="text-[11px] font-bold px-2 py-0.5 rounded bg-[#FFE135]/60 border border-[#111111]"
                    >
                      {fac}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-5 pt-3 border-t-2 border-[#111111]/15 flex justify-end">
                <NeoButton
                  size="sm"
                  variant={isOpen ? 'danger' : 'white'}
                  disabled={!isOpen || closingVenueId !== null}
                  onClick={() => {
                    setErrorMsg(null);
                    setConfirmVenue(venue);
                  }}
                >
                  {!isOpen ? 'Closed' : isClosing ? 'Closing...' : 'Close Venue'}
                </NeoButton>
              </div>
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
