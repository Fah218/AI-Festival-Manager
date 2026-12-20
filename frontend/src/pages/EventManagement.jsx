import React, { useState } from 'react';
import { Search, Lock, Filter, Plus } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../components/NeoUI';

const STATUS_COLORS = {
  Completed: 'bg-[#34D399] text-[#111111]',
  Ongoing: 'bg-[#FFE135] text-[#111111]',
  Scheduled: 'bg-[#38BDF8] text-[#111111]',
  Rescheduled: 'bg-[#FF6B35] text-white',
  Cancelled: 'bg-[#FF5D8F] text-white',
};

export default function EventManagement({ events, venues, onUpdateEventStatus }) {
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [updatingEventId, setUpdatingEventId] = useState(null);
  const [feedback, setFeedback] = useState(null);

  const handleStatusChange = async (eventId, nextStatus, currentStatus) => {
    if (!nextStatus || nextStatus === currentStatus || updatingEventId) return;
    setUpdatingEventId(eventId);
    setFeedback(null);
    try {
      const res = await onUpdateEventStatus(eventId, nextStatus);
      setFeedback({ type: 'success', text: res?.message || `Updated ${eventId} to ${nextStatus}.` });
    } catch (err) {
      setFeedback({ type: 'error', text: err?.message || `Failed to update ${eventId}.` });
    } finally {
      setUpdatingEventId(null);
    }
  };

  const categories = ['All', 'Tech', 'Cultural', 'Workshop', 'Keynote', 'Gaming', 'Sports'];
  const statuses = ['All', 'Completed', 'Ongoing', 'Scheduled', 'Rescheduled', 'Cancelled'];

  const filtered = events.filter((ev) => {
    const matchesSearch =
      ev.name.toLowerCase().includes(search.toLowerCase()) ||
      ev.speaker.toLowerCase().includes(search.toLowerCase()) ||
      ev.id.toLowerCase().includes(search.toLowerCase());
    const matchesCat = category === 'All' || ev.category === category;
    const matchesStatus = statusFilter === 'All' || ev.status === statusFilter;
    return matchesSearch && matchesCat && matchesStatus;
  });

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Event Management"
        subtitle="Manage all 30 festival events. Completed events are locked to preserve historical integrity."
      />

      {/* Filters */}
      <NeoCard className="p-4 bg-[#FFE135]">
        <div className="flex flex-col md:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[#111111]" />
            <input
              type="text"
              placeholder="Search by event name, ID, or speaker..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="neo-input w-full pl-10 pr-4 py-2 rounded-xl text-sm font-semibold"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="neo-input px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
          >
            {categories.map((c) => (
              <option key={c} value={c}>
                Category: {c}
              </option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="neo-input px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
          >
            {statuses.map((s) => (
              <option key={s} value={s}>
                Status: {s}
              </option>
            ))}
          </select>
        </div>
      </NeoCard>

      {feedback && (
        <NeoCard
          className={`p-3 flex items-center justify-between gap-3 ${
            feedback.type === 'error' ? 'bg-[#FF5D8F] text-white' : 'bg-[#34D399] text-[#111111]'
          }`}
        >
          <span className="text-xs font-bold">{feedback.text}</span>
          <NeoButton size="sm" variant="white" onClick={() => setFeedback(null)}>
            Dismiss
          </NeoButton>
        </NeoCard>
      )}

      {/* Events Table */}
      <NeoCard className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-[#111111] text-white text-xs uppercase tracking-wider">
                <th className="p-3.5 font-bold">ID</th>
                <th className="p-3.5 font-bold">Event &amp; Speaker</th>
                <th className="p-3.5 font-bold">Category</th>
                <th className="p-3.5 font-bold">Venue</th>
                <th className="p-3.5 font-bold">Time Slot</th>
                <th className="p-3.5 font-bold">Attendees</th>
                <th className="p-3.5 font-bold">Budget</th>
                <th className="p-3.5 font-bold">Status</th>
                <th className="p-3.5 font-bold text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y-2 divide-[#111111]/15 text-sm">
              {filtered.map((ev) => {
                const venue = venues.find((v) => v.id === ev.venueId);
                const isCompleted = ev.status === 'Completed';
                return (
                  <tr key={ev.id} className="hover:bg-[#FAF8F2] transition-colors">
                    <td className="p-3.5 font-mono-num font-bold">{ev.id}</td>
                    <td className="p-3.5">
                      <div className="font-bold text-[#111111]">{ev.name}</div>
                      <div className="text-xs text-[#111111]/65 font-medium">{ev.speaker}</div>
                    </td>
                    <td className="p-3.5">
                      <NeoBadge color="bg-[#FAF8F2]">{ev.category}</NeoBadge>
                    </td>
                    <td className="p-3.5 font-semibold text-xs">{venue?.name || ev.venueId}</td>
                    <td className="p-3.5 font-mono-num text-xs font-semibold">{ev.timeSlot}</td>
                    <td className="p-3.5 font-mono-num font-bold">{ev.expectedAttendees}</td>
                    <td className="p-3.5 font-mono-num font-bold">
                      ₹{ev.budget.toLocaleString('en-IN')}
                    </td>
                    <td className="p-3.5">
                      <NeoBadge color={STATUS_COLORS[ev.status] || 'bg-white'}>
                        {isCompleted && <Lock className="w-3 h-3" />}
                        {ev.status}
                      </NeoBadge>
                    </td>
                    <td className="p-3.5 text-right">
                      {isCompleted || ev.status === 'Cancelled' ? (
                        <span className="text-xs font-bold text-[#111111]/45 inline-flex items-center gap-1">
                          <Lock className="w-3 h-3" /> {isCompleted ? 'Locked' : 'Cancelled'}
                        </span>
                      ) : updatingEventId === ev.id ? (
                        <span className="text-xs font-bold text-[#7C3AED]">Updating...</span>
                      ) : (
                        <select
                          value={ev.status}
                          disabled={updatingEventId !== null}
                          onChange={(e) => handleStatusChange(ev.id, e.target.value, ev.status)}
                          className="neo-input px-2 py-1 rounded-lg text-xs font-bold cursor-pointer disabled:opacity-50"
                        >
                          <option value={ev.status}>{ev.status}</option>
                          {ev.status === 'Scheduled' && (
                            <>
                              <option value="Ongoing">Ongoing</option>
                              <option value="Cancelled">Cancelled</option>
                            </>
                          )}
                          {ev.status === 'Ongoing' && (
                            <option value="Completed">Mark Completed</option>
                          )}
                        </select>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </NeoCard>
    </div>
  );
}
