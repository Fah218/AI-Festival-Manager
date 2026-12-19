import React from 'react';
import { Wallet, TrendingUp, ShieldCheck } from 'lucide-react';
import { NeoCard, NeoBadge, StatCard, SectionHeader } from '../components/NeoUI';

export default function BudgetFinance({ festival, budgetItems, sponsors }) {
  const totalAllocated = budgetItems.reduce((acc, b) => acc + b.allocated, 0);
  const totalSpent = budgetItems.reduce((acc, b) => acc + b.spent, 0);
  const unspentCategory = totalAllocated - totalSpent;
  const initialPlanningBudget = festival?.initial_budget ?? totalAllocated;
  const availablePlanningBudget = festival?.current_available_budget ?? initialPlanningBudget;
  const totalSponsors = sponsors
    .filter((s) => s.status === 'Confirmed')
    .reduce((acc, s) => acc + s.contribution, 0);

  const formatINR = (n) => `₹${n.toLocaleString('en-IN')}`;

  return (
    <div className="space-y-6">
      <SectionHeader
        title="Budget & Finance"
        subtitle="Available event planning budget, historical category spending, and confirmed sponsors."
      />

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <StatCard
          title="Available Planning Budget"
          value={formatINR(availablePlanningBudget)}
          subtitle={`Initial Budget: ${formatINR(initialPlanningBudget)}`}
          icon={Wallet}
          bg="bg-[#FFE135]"
        />
        <StatCard
          title="Historical Actual Spent"
          value={formatINR(totalSpent)}
          subtitle={`Unspent Cat. Alloc: ${formatINR(unspentCategory)}`}
          icon={TrendingUp}
          bg="bg-[#8B5CF6] text-white"
        />
        <StatCard
          title="Confirmed Sponsors"
          value={formatINR(totalSponsors)}
          subtitle="Recorded Separately"
          icon={ShieldCheck}
          bg="bg-[#34D399]"
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <NeoCard className="p-5 lg:col-span-2">
          <h3 className="font-display text-lg font-bold mb-4">Category Breakdown</h3>
          <div className="space-y-4">
            {budgetItems.map((item) => {
              const pct = Math.min(100, Math.round((item.spent / item.allocated) * 100));
              return (
                <div key={item.id} className="p-3 rounded-xl bg-[#FAF8F2] border-2 border-[#111111]">
                  <div className="flex items-center justify-between text-sm font-bold mb-2">
                    <span>{item.category}</span>
                    <span className="font-mono-num">
                      {formatINR(item.spent)} / {formatINR(item.allocated)}
                    </span>
                  </div>
                  <div className="w-full h-4 bg-white border-2 border-[#111111] rounded-full overflow-hidden">
                    <div
                      className={`h-full border-r-2 border-[#111111] ${
                        pct > 85 ? 'bg-[#FF6B35]' : 'bg-[#8B5CF6]'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <div className="flex justify-between items-center mt-1.5 text-xs font-semibold">
                    <span>{pct}% used</span>
                    <NeoBadge color={item.status === 'Near Limit' ? 'bg-[#FF6B35] text-white' : 'bg-white'}>
                      {item.status}
                    </NeoBadge>
                  </div>
                </div>
              );
            })}
          </div>
        </NeoCard>

        <NeoCard className="p-5 bg-[#FAF8F2]">
          <h3 className="font-display text-lg font-bold mb-4">Sponsors</h3>
          <div className="space-y-3">
            {sponsors.map((sp) => (
              <div
                key={sp.id}
                className="p-4 rounded-xl bg-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111]"
              >
                <div className="flex items-center justify-between">
                  <span className="font-bold text-base">{sp.name}</span>
                  <NeoBadge
                    color={sp.status === 'Confirmed' ? 'bg-[#34D399]' : 'bg-[#FF5D8F] text-white'}
                  >
                    {sp.status}
                  </NeoBadge>
                </div>
                <div className="text-xs font-semibold text-[#111111]/70 mt-1">{sp.tier}</div>
                <div className="font-mono-num font-bold text-lg text-[#7C3AED] mt-2">
                  {formatINR(sp.contribution)}
                </div>
              </div>
            ))}
          </div>
        </NeoCard>
      </div>
    </div>
  );
}
