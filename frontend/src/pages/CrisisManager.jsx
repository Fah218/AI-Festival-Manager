import React, { useEffect, useState } from 'react';
import { AlertTriangle, Sparkles, CheckCircle2, Send, XCircle } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../components/NeoUI';

const CRISIS_TYPES = [
  { value: 'VenueClosure', label: 'Venue Closure' },
  { value: 'SpeakerCancellation', label: 'Speaker Cancellation' },
  { value: 'SponsorWithdrawal', label: 'Sponsor Withdrawal' },
  { value: 'BudgetReduction', label: 'Budget Reduction' },
];

const BUDGET_POLICIES = [
  { value: 'INITIAL_BUDGET', label: 'Initial / Revised Budget Cap' },
  { value: 'COMBINED_WITH_CONFIRMED_SPONSORS', label: 'Initial + Confirmed Sponsors' },
  { value: 'UNCONSTRAINED', label: 'Unconstrained (Report Cost Only)' },
];

export default function CrisisManager({
  events = [],
  venues = [],
  sponsors = [],
  festival = null,
  onSubmitCrisis,
}) {
  const [crisisType, setCrisisType] = useState('VenueClosure');
  const [description, setDescription] = useState('');
  const [affectedEventId, setAffectedEventId] = useState('E09');
  const [affectedVenueIds, setAffectedVenueIds] = useState(['V2']);
  const [affectedSponsorId, setAffectedSponsorId] = useState('S2');
  const [revisedBudget, setRevisedBudget] = useState('350000');
  const [budgetPolicy, setBudgetPolicy] = useState('INITIAL_BUDGET');

  const [submitting, setSubmitting] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [lastReport, setLastReport] = useState(null);

  const openVenues = venues.filter((v) => v.status === 'Open');
  const nonCompletedEvents = events.filter((e) => e.status !== 'Completed' && e.status !== 'Cancelled');
  const activeSponsors = sponsors.filter((s) => s.status !== 'Withdrawn');

  useEffect(() => {
    if (nonCompletedEvents.length > 0 && !nonCompletedEvents.some((e) => e.id === affectedEventId)) {
      setAffectedEventId(nonCompletedEvents[0].id);
    }
  }, [nonCompletedEvents, affectedEventId]);

  useEffect(() => {
    const openIds = new Set(openVenues.map((v) => v.id));
    setAffectedVenueIds((prev) => {
      const filtered = prev.filter((id) => openIds.has(id));
      if (filtered.length > 0) return filtered;
      return openVenues.length > 0 ? [openVenues[0].id] : [];
    });
  }, [venues]);

  useEffect(() => {
    if (activeSponsors.length > 0 && !activeSponsors.some((s) => s.id === affectedSponsorId)) {
      setAffectedSponsorId(activeSponsors[0].id);
    }
  }, [activeSponsors, affectedSponsorId]);

  const toggleVenueSelection = (vid) => {
    setAffectedVenueIds((prev) =>
      prev.includes(vid) ? prev.filter((id) => id !== vid) : [...prev, vid]
    );
  };

  const applyPreset = (preset) => {
    setErrorMsg(null);
    setCrisisType(preset.crisis_type);
    setDescription(preset.description);
    if (preset.affected_venue_ids) setAffectedVenueIds(preset.affected_venue_ids);
    if (preset.affected_event_id) setAffectedEventId(preset.affected_event_id);
    if (preset.affected_sponsor_id) setAffectedSponsorId(preset.affected_sponsor_id);
    if (preset.revised_budget !== undefined) setRevisedBudget(String(preset.revised_budget));
    if (preset.budget_policy) setBudgetPolicy(preset.budget_policy);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!description.trim()) return;

    const payload = {
      crisis_type: crisisType,
      description: description.trim(),
      budget_policy: budgetPolicy,
    };

    if (crisisType === 'SpeakerCancellation') {
      if (!affectedEventId) {
        setErrorMsg('Please select an event for Speaker Cancellation.');
        return;
      }
      payload.affected_event_id = affectedEventId;
    } else if (crisisType === 'VenueClosure') {
      if (affectedVenueIds.length === 0) {
        setErrorMsg('Please select at least one venue to close.');
        return;
      }
      payload.affected_venue_ids = affectedVenueIds;
    } else if (crisisType === 'SponsorWithdrawal') {
      if (!affectedSponsorId) {
        setErrorMsg('Please select a sponsor.');
        return;
      }
      payload.affected_sponsor_id = affectedSponsorId;
    } else if (crisisType === 'BudgetReduction') {
      const parsedBudget = Number(revisedBudget);
      if (Number.isNaN(parsedBudget) || parsedBudget < 0) {
        setErrorMsg('Please enter a valid non-negative revised budget.');
        return;
      }
      payload.revised_budget = parsedBudget;
    }

    setSubmitting(true);
    setErrorMsg(null);
    try {
      const report = await onSubmitCrisis(payload);
      setLastReport(report);
      setDescription('');
    } catch (err) {
      if (err?.status === 409 && err?.data) {
        setLastReport(err.data);
      }
      setErrorMsg(err?.message || 'Failed to process crisis.');
    } finally {
      setSubmitting(false);
    }
  };

  const formatINR = (val) => `₹${Number(val ?? 0).toLocaleString('en-IN')}`;

  const presets = [
    {
      label: 'Venue Closure (Rain V2)',
      crisis_type: 'VenueClosure',
      description: 'Heavy rain alert! Close Open Air Amphitheatre (V2) and relocate affected events.',
      affected_venue_ids: ['V2'],
      budget_policy: 'INITIAL_BUDGET',
    },
    {
      label: 'Speaker Cancellation (E09)',
      crisis_type: 'SpeakerCancellation',
      description: 'DJ Zephyr cancelled last minute due to flight delay.',
      affected_event_id: 'E09',
      budget_policy: 'INITIAL_BUDGET',
    },
    {
      label: 'Sponsor Withdrawal (S2)',
      crisis_type: 'SponsorWithdrawal',
      description: 'VoltEnergy Drinks withdrew their ₹75,000 sponsorship.',
      affected_sponsor_id: 'S2',
      budget_policy: 'INITIAL_BUDGET',
    },
    {
      label: '30% Budget Cut (₹3.5L)',
      crisis_type: 'BudgetReduction',
      description: 'Emergency 30% budget reduction from ₹5,00,000 to ₹3,50,000.',
      revised_budget: 350000,
      budget_policy: 'INITIAL_BUDGET',
    },
  ];

  return (
    <div className="space-y-6">
      <SectionHeader
        title="AI Crisis Manager"
        subtitle="Submit disruptions to the backend OR-Tools CP-SAT solver. Completed events remain locked."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <NeoCard className="p-6 lg:col-span-2 bg-[#FFE135]">
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle className="w-5 h-5 text-[#111111]" />
            <h3 className="font-display text-xl font-bold">Report Disruption</h3>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">Crisis Type</label>
                <select
                  value={crisisType}
                  onChange={(e) => setCrisisType(e.target.value)}
                  className="neo-input w-full px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
                >
                  {CRISIS_TYPES.map((ct) => (
                    <option key={ct.value} value={ct.value}>
                      {ct.label}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">Budget Policy</label>
                <select
                  value={budgetPolicy}
                  onChange={(e) => setBudgetPolicy(e.target.value)}
                  className="neo-input w-full px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
                >
                  {BUDGET_POLICIES.map((bp) => (
                    <option key={bp.value} value={bp.value}>
                      {bp.label}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {crisisType === 'SpeakerCancellation' && (
              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">Affected Event</label>
                <select
                  value={affectedEventId}
                  onChange={(e) => setAffectedEventId(e.target.value)}
                  className="neo-input w-full px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
                >
                  {nonCompletedEvents.map((ev) => (
                    <option key={ev.id} value={ev.id}>
                      {ev.id} • {ev.name} ({ev.speaker})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {crisisType === 'VenueClosure' && (
              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">
                  Venues to Close ({affectedVenueIds.length} selected)
                </label>
                <div className="flex flex-wrap gap-2">
                  {openVenues.map((v) => {
                    const selected = affectedVenueIds.includes(v.id);
                    return (
                      <button
                        type="button"
                        key={v.id}
                        onClick={() => toggleVenueSelection(v.id)}
                        className={`px-2.5 py-1.5 rounded-lg text-xs font-bold border-2 border-[#111111] cursor-pointer ${
                          selected ? 'bg-[#111111] text-white' : 'bg-white text-[#111111]'
                        }`}
                      >
                        {v.id} • {v.name} (Cap {v.capacity})
                      </button>
                    );
                  })}
                </div>
              </div>
            )}

            {crisisType === 'SponsorWithdrawal' && (
              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">Affected Sponsor</label>
                <select
                  value={affectedSponsorId}
                  onChange={(e) => setAffectedSponsorId(e.target.value)}
                  className="neo-input w-full px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
                >
                  {activeSponsors.map((sp) => (
                    <option key={sp.id} value={sp.id}>
                      {sp.id} • {sp.name} ({formatINR(sp.contribution)})
                    </option>
                  ))}
                </select>
              </div>
            )}

            {crisisType === 'BudgetReduction' && (
              <div>
                <label className="block text-xs font-extrabold uppercase mb-1">
                  Revised Budget Limit (INR) — Current:{' '}
                  {formatINR(festival?.current_available_budget ?? festival?.initial_budget ?? 500000)}
                </label>
                <input
                  type="number"
                  min="0"
                  step="1000"
                  value={revisedBudget}
                  onChange={(e) => setRevisedBudget(e.target.value)}
                  className="neo-input w-full px-3 py-2 rounded-xl text-sm font-bold"
                />
              </div>
            )}

            <textarea
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe the disruption (e.g., Heavy rain alert! Close V2 and relocate affected events...)"
              className="neo-input w-full p-4 rounded-xl text-sm font-semibold resize-none"
            />

            {errorMsg && (
              <div className="p-3 rounded-xl bg-[#FF5D8F] text-white border-2 border-[#111111] text-xs font-bold flex items-center gap-2">
                <XCircle className="w-4 h-4 shrink-0" />
                <span>{errorMsg}</span>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-bold text-[#111111]/80">
                Completed events are automatically protected &amp; locked.
              </span>
              <NeoButton type="submit" variant="dark" size="md" disabled={submitting || !description.trim()}>
                <Send className="w-4 h-4" />
                {submitting ? 'Solving & Validating...' : 'Analyze & Reschedule'}
              </NeoButton>
            </div>
          </form>

          <div className="mt-6 pt-4 border-t-2 border-[#111111]/20">
            <div className="text-xs font-extrabold uppercase tracking-wider mb-2.5">
              Quick Crisis Simulations:
            </div>
            <div className="flex flex-wrap gap-2">
              {presets.map((preset) => (
                <NeoButton
                  key={preset.label}
                  variant="white"
                  size="sm"
                  onClick={() => applyPreset(preset)}
                >
                  {preset.label}
                </NeoButton>
              ))}
            </div>
          </div>
        </NeoCard>

        <NeoCard className="p-5 bg-white flex flex-col justify-between">
          <div>
            <h3 className="font-display text-lg font-bold flex items-center gap-2 mb-3">
              <Sparkles className="w-5 h-5 text-[#8B5CF6]" />
              Deterministic Guardrails
            </h3>
            <ul className="space-y-2.5 text-xs font-semibold text-[#111111]/80">
              <li className="p-2.5 rounded-lg bg-[#FAF8F2] border-2 border-[#111111]">
                1. <strong>Immutable History:</strong> Completed events are never modified.
              </li>
              <li className="p-2.5 rounded-lg bg-[#FAF8F2] border-2 border-[#111111]">
                2. <strong>Capacity Check:</strong> Relocated events only move to venues with sufficient capacity.
              </li>
              <li className="p-2.5 rounded-lg bg-[#FAF8F2] border-2 border-[#111111]">
                3. <strong>Atomic Rollback:</strong> Infeasible schedules are never persisted.
              </li>
            </ul>
          </div>
        </NeoCard>
      </div>

      {lastReport && (
        <NeoCard
          className={`p-6 ${
            lastReport.overall_status === 'RESOLVED' ? 'bg-[#34D399]/20' : 'bg-[#FF5D8F]/20'
          }`}
        >
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div className="flex items-center gap-2">
              {lastReport.overall_status === 'RESOLVED' ? (
                <CheckCircle2 className="w-6 h-6 text-[#111111]" />
              ) : (
                <XCircle className="w-6 h-6 text-[#111111]" />
              )}
              <h3 className="font-display text-xl font-bold">
                {lastReport.crisis_type} — {lastReport.overall_status}
              </h3>
            </div>
            <div className="flex flex-wrap gap-2">
              <NeoBadge color="bg-[#111111] text-white">
                Validation: {lastReport.validation_passed ? 'PASSED' : 'FAILED'}
              </NeoBadge>
              {lastReport.previous_version_number !== null && (
                <NeoBadge color="bg-white text-[#111111]">
                  Version: v{lastReport.previous_version_number} →{' '}
                  {lastReport.new_version_number ? `v${lastReport.new_version_number}` : 'Rolled Back'}
                </NeoBadge>
              )}
            </div>
          </div>

          <p className="mt-3 text-sm font-semibold text-[#111111]">{lastReport.diagnostics}</p>

          <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-bold">
            <div className="p-3 rounded-xl bg-white border-2 border-[#111111]">
              <div className="text-[#111111]/65">Moved</div>
              <div className="font-mono-num text-lg">{lastReport.events_moved?.length ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-white border-2 border-[#111111]">
              <div className="text-[#111111]/65">Cancelled</div>
              <div className="font-mono-num text-lg">{lastReport.events_cancelled?.length ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-white border-2 border-[#111111]">
              <div className="text-[#111111]/65">Unchanged</div>
              <div className="font-mono-num text-lg">{lastReport.events_unchanged?.length ?? 0}</div>
            </div>
            <div className="p-3 rounded-xl bg-white border-2 border-[#111111]">
              <div className="text-[#111111]/65">Planned Cost</div>
              <div className="font-mono-num text-lg">{formatINR(lastReport.total_planned_cost)}</div>
            </div>
          </div>

          {(lastReport.previous_budget_limit !== null || lastReport.revised_budget_limit !== null) && (
            <div className="mt-3 text-xs font-bold text-[#111111]">
              Budget Limit: {formatINR(lastReport.previous_budget_limit)} →{' '}
              {formatINR(lastReport.revised_budget_limit)} • Unassigned Volunteers:{' '}
              {lastReport.unassigned_volunteer_count}
            </div>
          )}

          {lastReport.events_moved?.length > 0 && (
            <div className="mt-4 space-y-2">
              <div className="text-xs font-extrabold uppercase">Moved Events:</div>
              {lastReport.events_moved.map((m) => (
                <div key={m.event_id} className="p-2.5 rounded-lg bg-white border-2 border-[#111111] text-xs font-semibold">
                  <strong>{m.event_id} • {m.event_name}</strong>: {m.from_venue_id} (Day {m.from_day} {m.from_start}) →{' '}
                  {m.to_venue_id} (Day {m.to_day} {m.to_start}) — {m.reason}
                </div>
              ))}
            </div>
          )}

          {lastReport.events_cancelled?.length > 0 && (
            <div className="mt-4 space-y-2">
              <div className="text-xs font-extrabold uppercase">Cancelled / Unassigned Events:</div>
              {lastReport.events_cancelled.map((c) => (
                <div key={c.event_id} className="p-2.5 rounded-lg bg-white border-2 border-[#111111] text-xs font-semibold">
                  <strong>{c.event_id} • {c.event_name}</strong>: {c.reason}
                </div>
              ))}
            </div>
          )}
        </NeoCard>
      )}
    </div>
  );
}
