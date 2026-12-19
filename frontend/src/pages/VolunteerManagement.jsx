import React, { useState } from 'react';
import { Search, Phone } from 'lucide-react';
import { NeoCard, NeoBadge, SectionHeader } from '../components/NeoUI';

export default function VolunteerManagement({ volunteers, events }) {
  const [search, setSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('All');

  const roles = ['All', 'Stage Ops', 'Crowd Control', 'Tech Support', 'Hospitality', 'Security', 'Medical'];

  const filtered = volunteers.filter((v) => {
    const matchesSearch =
      v.name.toLowerCase().includes(search.toLowerCase()) ||
      v.id.toLowerCase().includes(search.toLowerCase());
    const matchesRole = roleFilter === 'All' || v.role === roleFilter;
    return matchesSearch && matchesRole;
  });

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Volunteer Management"
        subtitle="50 student volunteers allocated across 30 events and 6 operational roles."
      />

      <NeoCard className="p-4 bg-[#8B5CF6]">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-[#111111]" />
            <input
              type="text"
              placeholder="Search volunteer by name or ID..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="neo-input w-full pl-10 pr-4 py-2 rounded-xl text-sm font-semibold"
            />
          </div>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="neo-input px-3 py-2 rounded-xl text-sm font-bold cursor-pointer"
          >
            {roles.map((r) => (
              <option key={r} value={r}>
                Role: {r}
              </option>
            ))}
          </select>
        </div>
      </NeoCard>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {filtered.map((vol) => {
          const ev = events.find((e) => e.id === vol.assignedEventId);
          return (
            <NeoCard key={vol.id} interactive className="p-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="font-mono-num text-xs font-bold text-[#7C3AED]">{vol.id}</span>
                  <h3 className="font-display font-bold text-base">{vol.name}</h3>
                </div>
                <NeoBadge
                  color={
                    vol.status === 'Active'
                      ? 'bg-[#34D399]'
                      : vol.status === 'Standby'
                      ? 'bg-[#FFE135]'
                      : 'bg-[#FAF8F2]'
                  }
                >
                  {vol.status}
                </NeoBadge>
              </div>
              <div className="mt-3 space-y-1.5 text-xs font-semibold text-[#111111]/80">
                <div>
                  Role: <span className="font-bold text-[#111111]">{vol.role}</span>
                </div>
                <div>
                  Assigned: <span className="font-bold text-[#111111]">{ev ? `${ev.id} • ${ev.name}` : vol.assignedEventId}</span>
                </div>
                <div>Shift: {vol.shift}</div>
                <div className="flex items-center gap-1 pt-1 text-[#7C3AED] font-mono-num">
                  <Phone className="w-3 h-3" /> {vol.phone}
                </div>
              </div>
            </NeoCard>
          );
        })}
      </div>
    </div>
  );
}
