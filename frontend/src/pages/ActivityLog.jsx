import React, { useState } from 'react';
import { History } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../components/NeoUI';

export default function ActivityLog({ logs }) {
  const [filter, setFilter] = useState('All');
  const types = ['All', 'Crisis', 'Completed', 'System', 'Manual'];

  const filtered = filter === 'All' ? logs : logs.filter((l) => l.type === filter);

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
        {filtered.map((log) => (
          <NeoCard key={log.id} className="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="space-y-1">
              <div className="flex items-center gap-2 flex-wrap">
                <NeoBadge
                  color={
                    log.type === 'Crisis'
                      ? 'bg-[#FF5D8F] text-white'
                      : log.type === 'Completed'
                      ? 'bg-[#34D399]'
                      : 'bg-[#FFE135]'
                  }
                >
                  {log.type}
                </NeoBadge>
                <span className="font-mono-num text-xs font-bold text-[#111111]/60">
                  {log.id} • {log.timestamp}
                </span>
                <span className="text-xs font-bold text-[#7C3AED]">by {log.actor}</span>
              </div>
              <h4 className="font-display font-bold text-base">{log.title}</h4>
              <p className="text-xs font-medium text-[#111111]/80">{log.description}</p>
            </div>
            <div className="shrink-0">
              <NeoBadge color="bg-[#FAF8F2]">{log.impact}</NeoBadge>
            </div>
          </NeoCard>
        ))}
      </div>
    </div>
  );
}
