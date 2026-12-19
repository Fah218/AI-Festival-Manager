import React from 'react';
import {
  Users,
  CalendarCheck,
  Wallet,
  MapPin,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Sparkles,
} from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, StatCard, SectionHeader } from '../components/NeoUI';

export default function OverviewDashboard({
  festival,
  events,
  venues,
  volunteers,
  budgetItems,
  logs,
  setActivePage,
}) {
  const totalAllocated = budgetItems.reduce((acc, b) => acc + b.allocated, 0);
  const totalSpent = budgetItems.reduce((acc, b) => acc + b.spent, 0);
  const unspentCategory = totalAllocated - totalSpent;
  const initialPlanningBudget = festival?.initial_budget ?? totalAllocated;
  const availablePlanningBudget = festival?.current_available_budget ?? initialPlanningBudget;

  const completedCount = events.filter((e) => e.status === 'Completed').length;
  const ongoingCount = events.filter((e) => e.status === 'Ongoing').length;
  const scheduledCount = events.filter((e) => e.status === 'Scheduled').length;
  const rescheduledCount = events.filter((e) => e.status === 'Rescheduled').length;
  const cancelledCount = events.filter((e) => e.status === 'Cancelled').length;

  const openVenues = venues.filter((v) => v.status === 'Open').length;
  const activeVolunteers = volunteers.filter((v) => v.status === 'Active').length;

  const formatINR = (n) => `₹${n.toLocaleString('en-IN')}`;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Festival Command Overview"
        subtitle="Real-time deterministic schedule, resource utilization, and AI crisis readiness."
        action={
          <div className="flex gap-2">
            <NeoButton variant="yellow" size="sm" onClick={() => setActivePage('schedule')}>
              View Schedule
            </NeoButton>
            <NeoButton variant="orange" size="sm" onClick={() => setActivePage('crisis')}>
              <AlertTriangle className="w-4 h-4" />
              Simulate Crisis
            </NeoButton>
          </div>
        }
      />

      {/* Top KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <StatCard
          title="Expected Attendees"
          value={(festival?.total_attendees ?? 5000).toLocaleString('en-IN')}
          subtitle="Across 3 Festival Days"
          icon={Users}
          bg="bg-[#FFE135]"
          badgeText="Peak: 2,000"
          badgeColor="bg-white text-[#111111]"
        />
        <StatCard
          title="Events Status"
          value={`${events.length} Total`}
          subtitle={`${completedCount} Done • ${ongoingCount} Live`}
          icon={CalendarCheck}
          bg="bg-[#8B5CF6] text-white"
          badgeText={`${rescheduledCount} Rescheduled`}
          badgeColor="bg-[#FFE135] text-[#111111]"
        />
        <StatCard
          title="Available Planning Budget"
          value={formatINR(availablePlanningBudget)}
          subtitle={`Unspent Cat. Alloc: ${formatINR(unspentCategory)}`}
          icon={Wallet}
          bg="bg-[#34D399]"
          badgeText={`${initialPlanningBudget > 0 ? Math.round((availablePlanningBudget / initialPlanningBudget) * 100) : 0}% of ₹5L`}
          badgeColor="bg-white text-[#111111]"
        />
        <StatCard
          title="Venues & Volunteers"
          value={`${openVenues}/${venues.length} Open`}
          subtitle={`${activeVolunteers}/${volunteers.length} Volunteers Active`}
          icon={MapPin}
          bg="bg-[#FF6B35]"
          badgeText="0 Conflicts"
          badgeColor="bg-[#FFE135] text-[#111111]"
        />
      </div>

      {/* Middle Row: Event Breakdown + Venue Utilization */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Event Status Breakdown */}
        <NeoCard className="p-5 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-display text-lg font-bold">Event Pipeline (30 Events)</h3>
            <NeoBadge color="bg-[#FAF8F2]">Deterministic Lock</NeoBadge>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-5">
            {[
              { label: 'Completed', count: completedCount, color: 'bg-[#34D399]' },
              { label: 'Ongoing', count: ongoingCount, color: 'bg-[#FFE135]' },
              { label: 'Scheduled', count: scheduledCount, color: 'bg-[#38BDF8]' },
              { label: 'Rescheduled', count: rescheduledCount, color: 'bg-[#FF6B35] text-white' },
              { label: 'Cancelled', count: cancelledCount, color: 'bg-[#FF5D8F] text-white' },
            ].map((item) => (
              <div
                key={item.label}
                className={`p-3 rounded-xl border-2 border-[#111111] shadow-[2px_2px_0px_#111111] ${item.color}`}
              >
                <div className="font-mono-num text-2xl font-bold">{item.count}</div>
                <div className="text-xs font-bold mt-0.5">{item.label}</div>
              </div>
            ))}
          </div>

          {/* Upcoming / Live Highlights */}
          <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#111111]/70 mb-3">
            Live &amp; Next Up
          </h4>
          <div className="space-y-2.5">
            {events
              .filter((e) => e.status === 'Ongoing' || e.status === 'Scheduled')
              .slice(0, 4)
              .map((ev) => {
                const venue = venues.find((v) => v.id === ev.venueId);
                return (
                  <div
                    key={ev.id}
                    className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 p-3 rounded-xl bg-[#FAF8F2] border-2 border-[#111111]"
                  >
                    <div className="flex items-center gap-3">
                      <span className="font-mono-num text-xs font-bold px-2 py-1 rounded bg-[#111111] text-white">
                        {ev.id}
                      </span>
                      <div>
                        <div className="font-bold text-sm">{ev.name}</div>
                        <div className="text-xs font-medium text-[#111111]/70">
                          {venue?.name} • {ev.timeSlot}
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <NeoBadge
                        color={
                          ev.status === 'Ongoing'
                            ? 'bg-[#FFE135] text-[#111111]'
                            : 'bg-white text-[#111111]'
                        }
                      >
                        {ev.status === 'Ongoing' ? <Clock className="w-3 h-3" /> : null}
                        {ev.status}
                      </NeoBadge>
                    </div>
                  </div>
                );
              })}
          </div>
        </NeoCard>

        {/* Recent Activity & AI Decisions */}
        <NeoCard className="p-5 flex flex-col justify-between bg-[#FAF8F2]">
          <div>
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-display text-lg font-bold flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-[#8B5CF6]" />
                Decision Log
              </h3>
              <button
                onClick={() => setActivePage('logs')}
                className="text-xs font-bold underline hover:text-[#8B5CF6] cursor-pointer"
              >
                View All
              </button>
            </div>
            <div className="space-y-3">
              {logs.slice(0, 4).map((log) => (
                <div
                  key={log.id}
                  className="p-3 rounded-xl bg-white border-2 border-[#111111] shadow-[2px_2px_0px_#111111]"
                >
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <NeoBadge
                      color={
                        log.type === 'Crisis'
                          ? 'bg-[#FF5D8F] text-white'
                          : log.type === 'Completed'
                          ? 'bg-[#34D399] text-[#111111]'
                          : 'bg-[#FFE135] text-[#111111]'
                      }
                    >
                      {log.type}
                    </NeoBadge>
                    <span className="text-[11px] font-mono-num text-[#111111]/60">
                      {log.timestamp}
                    </span>
                  </div>
                  <div className="font-bold text-xs mt-1">{log.title}</div>
                  <p className="text-xs text-[#111111]/75 mt-1 line-clamp-2">{log.description}</p>
                </div>
              ))}
            </div>
          </div>

          <NeoButton
            variant="primary"
            className="w-full mt-4"
            onClick={() => setActivePage('crisis')}
          >
            Open AI Crisis Manager
            <ArrowRight className="w-4 h-4" />
          </NeoButton>
        </NeoCard>
      </div>
    </div>
  );
}
