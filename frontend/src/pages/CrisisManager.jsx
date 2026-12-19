import React, { useState } from 'react';
import { AlertTriangle, Sparkles, CheckCircle2, Send, ShieldAlert } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../components/NeoUI';
import { PRESET_CRISES } from '../data/festivalData';

export default function CrisisManager({ onResolveCrisis }) {
  const [prompt, setPrompt] = useState('');
  const [lastResult, setLastResult] = useState(null);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!prompt.trim()) return;
    const result = onResolveCrisis(prompt.trim());
    setLastResult(result);
    setPrompt('');
  };

  return (
    <div className="space-y-6">
      <SectionHeader
        title="AI Crisis Manager"
        subtitle="Describe any disruption in plain English. AI interprets the intent; deterministic logic validates & reschedules."
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <NeoCard className="p-6 lg:col-span-2 bg-[#FFE135]">
          <div className="flex items-center gap-2 mb-3">
            <AlertTriangle className="w-5 h-5 text-[#111111]" />
            <h3 className="font-display text-xl font-bold">Report Disruption</h3>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <textarea
              rows={4}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="e.g., Heavy rain alert! Close Open Air Amphitheatre (V2) and move EDM Night to an indoor venue..."
              className="neo-input w-full p-4 rounded-xl text-sm font-semibold resize-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs font-bold text-[#111111]/80">
                Completed events are automatically protected &amp; locked.
              </span>
              <NeoButton type="submit" variant="dark" size="md" disabled={!prompt.trim()}>
                <Send className="w-4 h-4" />
                Analyze &amp; Reschedule
              </NeoButton>
            </div>
          </form>

          <div className="mt-6 pt-4 border-t-2 border-[#111111]/20">
            <div className="text-xs font-extrabold uppercase tracking-wider mb-2.5">
              Quick Crisis Simulations:
            </div>
            <div className="flex flex-wrap gap-2">
              {PRESET_CRISES.map((preset) => (
                <NeoButton
                  key={preset.label}
                  variant="white"
                  size="sm"
                  onClick={() => setPrompt(preset.prompt)}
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
                3. <strong>Budget Cap:</strong> Total spend strictly stays within ₹5,00,000.
              </li>
            </ul>
          </div>
        </NeoCard>
      </div>

      {lastResult && (
        <NeoCard className="p-6 bg-[#34D399]/20">
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-6 h-6 text-[#111111]" />
              <h3 className="font-display text-xl font-bold">{lastResult.title}</h3>
            </div>
            <NeoBadge color="bg-[#111111] text-white">{lastResult.type}</NeoBadge>
          </div>
          <p className="mt-3 text-sm font-semibold text-[#111111]">{lastResult.explanation}</p>
          <div className="mt-4 flex flex-wrap gap-2">
            {lastResult.actions.map((act, idx) => (
              <NeoBadge key={idx} color="bg-white text-[#111111]">
                {act}
              </NeoBadge>
            ))}
          </div>
        </NeoCard>
      )}
    </div>
  );
}
