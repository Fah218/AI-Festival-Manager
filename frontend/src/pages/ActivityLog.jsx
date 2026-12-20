import React, { useState } from 'react';
import { ChevronDown, ChevronUp, ArrowRight } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../components/NeoUI';
import { formatTime24To12 } from '../api/client';

function formatInr(val) {
  if (val === null || val === undefined || val === '') return '—';
  const num = Number(val);
  if (Number.isNaN(num)) return String(val);
  return `₹${num.toLocaleString('en-IN')}`;
}

function formatStateSummary(log) {
  const prev = log.previousState;
  const next = log.newState;
  if (!prev && !next) return null;

  if (prev?.venue_id !== undefined && next?.venue_id !== undefined && (prev.venue_id !== next.venue_id || prev.start_time !== next.start_time)) {
    const fromLabel = `${prev.venue_id || 'None'} (${prev.start_time ? formatTime24To12(prev.start_time) : 'TBD'})`;
    const toLabel = `${next.venue_id || 'None'} (${next.start_time ? formatTime24To12(next.start_time) : 'TBD'})`;
    return { from: fromLabel, to: toLabel };
  }
  if (prev?.status && next?.status && prev.status !== next.status) {
    return { from: prev.status, to: next.status };
  }
  if (next?.budget_changes) {
    return {
      from: formatInr(next.budget_changes.previous_budget),
      to: formatInr(next.budget_changes.new_budget),
    };
  }
  if (prev?.schedule_version !== undefined && next?.schedule_version !== undefined) {
    return { from: `v${prev.schedule_version}`, to: `v${next.schedule_version}` };
  }
  return null;
}

function volunteerActionColor(action) {
  if (action === 'released') return 'bg-[#FF5D8F] text-white';
  if (action === 'reassigned') return 'bg-[#FF6B35] text-white';
  if (action === 'newly_assigned') return 'bg-[#38BDF8]';
  if (action === 'completed') return 'bg-[#34D399]';
  return 'bg-[#FAF8F2]';
}

export default function ActivityLog({ logs }) {
  const [filter, setFilter] = useState('All');
  const [expandedIds, setExpandedIds] = useState({});
  const types = ['All', 'Crisis', 'Completed', 'System', 'Manual'];

  const filtered = filter === 'All' ? logs : logs.filter((l) => l.type === filter);

  const toggleExpand = (id) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Activity & Change Log"
        subtitle="Complete audit trail explaining every AI-assisted and deterministic schedule or budget change."
        action={
          <div className="flex flex-wrap gap-2">
            {types.map((t) => (
              <button
                key={t}
                onClick={() => setFilter(t)}
                className={`neo-btn px-3 py-1.5 rounded-lg text-xs ${
                  filter === t ? 'bg-[#111111] text-white' : 'bg-white text-[#111111]'
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        }
      />

      <div className="space-y-3">
        {filtered.map((log) => {
          const prev = log.previousState || {};
          const next = log.newState || {};
          const eventChanges = Array.isArray(next.event_changes) ? next.event_changes : [];
          const volunteerChanges = Array.isArray(next.volunteer_changes) ? next.volunteer_changes : [];
          const venueChanges = Array.isArray(next.venue_changes) ? next.venue_changes : [];
          const budgetChanges = next.budget_changes || null;
          const hasDetails =
            Boolean(log.previousState) ||
            Boolean(log.newState) ||
            eventChanges.length > 0 ||
            volunteerChanges.length > 0 ||
            venueChanges.length > 0 ||
            Boolean(budgetChanges);
          const isExpanded = Boolean(expandedIds[log.id]);
          const stateSummary = formatStateSummary(log);

          return (
            <NeoCard key={log.id} className="p-4 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <NeoBadge
                      color={
                        log.type === 'Crisis'
                          ? 'bg-[#FF5D8F] text-white'
                          : log.type === 'Completed'
                          ? 'bg-[#34D399]'
                          : log.type === 'Manual'
                          ? 'bg-[#38BDF8]'
                          : 'bg-[#FFE135]'
                      }
                    >
                      {log.type}
                    </NeoBadge>
                    <span className="font-mono-num text-[11px] font-bold px-2 py-0.5 rounded bg-[#FAF8F2] border border-[#111111]">
                      {log.changeType}
                    </span>
                    <span className="font-mono-num text-xs font-bold text-[#111111]/60">
                      {log.id} • {log.timestamp}
                    </span>
                    <span className="text-xs font-bold text-[#7C3AED]">by {log.actor}</span>
                  </div>
                  <h4 className="font-display font-bold text-base">{log.title}</h4>
                  <p className="text-xs font-medium text-[#111111]/80">{log.description}</p>
                  {stateSummary && (
                    <div className="flex items-center gap-1.5 text-xs font-bold pt-0.5 flex-wrap">
                      <span className="px-2 py-0.5 rounded bg-[#FAF8F2] border border-[#111111]/40">
                        {stateSummary.from}
                      </span>
                      <ArrowRight className="w-3.5 h-3.5 text-[#7C3AED]" />
                      <span className="px-2 py-0.5 rounded bg-[#FFE135] border border-[#111111]">
                        {stateSummary.to}
                      </span>
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <NeoBadge color="bg-[#FAF8F2]">{log.impact}</NeoBadge>
                  {hasDetails && (
                    <button
                      type="button"
                      onClick={() => toggleExpand(log.id)}
                      className="neo-btn px-3 py-1.5 rounded-lg text-xs bg-white hover:bg-[#FFE135] flex items-center gap-1 cursor-pointer"
                    >
                      <span>{isExpanded ? 'Hide Details' : 'Details'}</span>
                      {isExpanded ? (
                        <ChevronUp className="w-3.5 h-3.5" />
                      ) : (
                        <ChevronDown className="w-3.5 h-3.5" />
                      )}
                    </button>
                  )}
                </div>
              </div>

              {isExpanded && (
                <div className="pt-3 border-t-2 border-[#111111]/15 space-y-3 text-xs">
                  {venueChanges.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="font-display font-bold text-xs uppercase tracking-wider text-[#111111]/75">
                        Venue Changes
                      </div>
                      {venueChanges.map((vc) => (
                        <div
                          key={vc.venue_id}
                          className="p-2.5 rounded-lg bg-[#FAF8F2] border border-[#111111] space-y-1"
                        >
                          <div className="font-bold">
                            {vc.venue_id} — {vc.venue_name}: {vc.previous_status} → {vc.new_status}
                          </div>
                          {vc.affected_events?.length > 0 && (
                            <div className="text-[11px] font-semibold text-[#111111]/80 space-y-0.5">
                              {vc.affected_events.map((ae) => (
                                <div key={ae.event_id}>
                                  • {ae.event_id} ({ae.event_name}):{' '}
                                  {ae.outcome === 'Moved'
                                    ? `Moved to ${ae.to_venue_id} — ${ae.to_venue_name}`
                                    : 'Cancelled'}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {eventChanges.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="font-display font-bold text-xs uppercase tracking-wider text-[#111111]/75">
                        Event Changes ({eventChanges.length})
                      </div>
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                        {eventChanges.map((ec) => (
                          <div
                            key={`${ec.event_id}-${ec.change_type}`}
                            className="p-2.5 rounded-lg bg-[#FAF8F2] border border-[#111111] space-y-1"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-bold">
                                {ec.event_id}: {ec.event_name}
                              </span>
                              <NeoBadge color="bg-white">{ec.change_type}</NeoBadge>
                            </div>
                            <div className="text-[11px] font-semibold text-[#111111]/80">
                              Previous: {ec.from_venue_id || 'None'}{' '}
                              {ec.from_venue_name ? `(${ec.from_venue_name})` : ''} •{' '}
                              {ec.from_start ? formatTime24To12(ec.from_start) : 'TBD'}
                              {ec.from_end ? `–${formatTime24To12(ec.from_end)}` : ''} •{' '}
                              {ec.from_status}
                            </div>
                            <div className="text-[11px] font-bold text-[#111111]">
                              Updated: {ec.to_venue_id || 'None'}{' '}
                              {ec.to_venue_name ? `(${ec.to_venue_name})` : ''} •{' '}
                              {ec.to_start ? formatTime24To12(ec.to_start) : 'Cancelled'}
                              {ec.to_end ? `–${formatTime24To12(ec.to_end)}` : ''} •{' '}
                              {ec.to_status}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {volunteerChanges.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="font-display font-bold text-xs uppercase tracking-wider text-[#111111]/75">
                        Volunteer Changes ({volunteerChanges.length})
                      </div>
                      <div className="space-y-1.5">
                        {volunteerChanges.map((vc, idx) => (
                          <div
                            key={`${vc.volunteer_id}-${vc.event_id}-${idx}`}
                            className="p-2 rounded-lg bg-[#FAF8F2] border border-[#111111] flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                          >
                            <div>
                              <span className="font-mono-num font-bold text-[#7C3AED] mr-1.5">
                                {vc.volunteer_id}
                              </span>
                              <span className="font-bold">{vc.volunteer_name}</span>
                              <span className="text-[#111111]/75 font-semibold ml-1.5">
                                • {vc.previous_event_id || 'Unassigned'} →{' '}
                                {vc.new_event_id || 'Released'} (
                                {vc.previous_assignment_status || 'None'} →{' '}
                                {vc.new_assignment_status})
                              </span>
                              {vc.reason && (
                                <div className="text-[11px] text-[#111111]/70 mt-0.5">
                                  {vc.reason}
                                </div>
                              )}
                            </div>
                            <NeoBadge color={volunteerActionColor(vc.action)}>
                              {vc.action}
                            </NeoBadge>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {budgetChanges && (
                    <div className="space-y-1.5">
                      <div className="font-display font-bold text-xs uppercase tracking-wider text-[#111111]/75">
                        Budget & Financial Changes
                      </div>
                      <div className="p-2.5 rounded-lg bg-[#FAF8F2] border border-[#111111] grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
                        <div>
                          <div className="text-[#111111]/65 font-semibold">Planning Budget</div>
                          <div className="font-bold">
                            {formatInr(budgetChanges.previous_budget)} →{' '}
                            {formatInr(budgetChanges.new_budget)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[#111111]/65 font-semibold">Change Amount</div>
                          <div className="font-bold">{formatInr(budgetChanges.change_amount)}</div>
                        </div>
                        <div>
                          <div className="text-[#111111]/65 font-semibold">Planned Event Cost</div>
                          <div className="font-bold">
                            {formatInr(budgetChanges.previous_planned_cost)} →{' '}
                            {formatInr(budgetChanges.new_planned_cost)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[#111111]/65 font-semibold">Remaining Funds</div>
                          <div className="font-bold">
                            {formatInr(budgetChanges.previous_remaining_funds)} →{' '}
                            {formatInr(budgetChanges.new_remaining_funds)}
                          </div>
                        </div>
                        {budgetChanges.sponsor_id && (
                          <div className="col-span-2 sm:col-span-4 font-semibold">
                            Sponsor Withdrawn: {budgetChanges.sponsor_id} (
                            {budgetChanges.sponsor_name}) —{' '}
                            {formatInr(budgetChanges.withdrawal_amount)}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {!venueChanges.length &&
                    !eventChanges.length &&
                    !volunteerChanges.length &&
                    !budgetChanges && (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        <div className="p-2.5 rounded-lg bg-[#FAF8F2] border border-[#111111]/40">
                          <div className="font-bold mb-1">Previous State</div>
                          <pre className="text-[11px] whitespace-pre-wrap font-mono-num">
                            {JSON.stringify(prev, null, 2)}
                          </pre>
                        </div>
                        <div className="p-2.5 rounded-lg bg-[#FAF8F2] border border-[#111111]/40">
                          <div className="font-bold mb-1">New State</div>
                          <pre className="text-[11px] whitespace-pre-wrap font-mono-num">
                            {JSON.stringify(next, null, 2)}
                          </pre>
                        </div>
                      </div>
                    )}
                </div>
              )}
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
