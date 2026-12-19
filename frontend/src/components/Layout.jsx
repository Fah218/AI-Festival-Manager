import React, { useState } from 'react';
import {
  LayoutDashboard,
  CalendarDays,
  Clock,
  MapPin,
  Users,
  Wallet,
  AlertTriangle,
  History,
  Menu,
  X,
  Zap,
} from 'lucide-react';
import { NeoBadge, NeoButton } from './NeoUI';

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'events', label: 'Events (30)', icon: CalendarDays },
  { id: 'schedule', label: 'Schedule Planner', icon: Clock },
  { id: 'venues', label: 'Venues (10)', icon: MapPin },
  { id: 'volunteers', label: 'Volunteers (50)', icon: Users },
  { id: 'budget', label: 'Budget & Finance', icon: Wallet },
  { id: 'crisis', label: 'Crisis Manager', icon: AlertTriangle, highlight: true },
  { id: 'logs', label: 'Activity & Log', icon: History },
];

export default function Layout({
  activePage,
  setActivePage,
  children,
  remainingBudget,
  activeCrisesCount,
  onSwitchToStudent,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const formatINR = (num) => `₹${num.toLocaleString('en-IN')}`;

  return (
    <div className="min-h-screen flex flex-col lg:flex-row bg-[#FAF8F2] text-[#111111]">
      {/* Mobile Header */}
      <div className="lg:hidden flex items-center justify-between px-4 py-3 bg-[#FFE135] border-b-[3px] border-[#111111] sticky top-0 z-40">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-[#8B5CF6] border-2 border-[#111111] flex items-center justify-center text-white font-bold">
            <Zap className="w-5 h-5" />
          </div>
          <span className="font-display font-bold text-lg tracking-tight">FESTIVAL.AI</span>
        </div>
        <button
          onClick={() => setMobileOpen(!mobileOpen)}
          className="p-2 rounded-lg bg-white border-2 border-[#111111] shadow-[2px_2px_0px_#111111]"
          aria-label="Toggle Menu"
        >
          {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
        </button>
      </div>

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-50 h-screen w-68 shrink-0 bg-[#FFFFFF] border-r-[3px] border-[#111111] flex flex-col justify-between transition-transform duration-200 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div>
          {/* Brand */}
          <div className="p-5 bg-[#8B5CF6] border-b-[3px] border-[#111111] text-white">
            <div className="flex items-center gap-2.5">
              <div className="w-10 h-10 rounded-xl bg-[#FFE135] text-[#111111] border-2 border-[#111111] shadow-[2px_2px_0px_#111111] flex items-center justify-center">
                <Zap className="w-6 h-6 stroke-[2.5]" />
              </div>
              <div>
                <h1 className="font-display font-bold text-xl leading-none">FESTIVAL.AI</h1>
                <p className="text-xs font-bold text-[#FFE135] mt-1 uppercase tracking-wider">
                  Crisis Command
                </p>
              </div>
            </div>
          </div>

          {/* Nav Links */}
          <nav className="p-3 space-y-1.5 overflow-y-auto max-h-[calc(100vh-200px)]">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const isActive = activePage === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => {
                    setActivePage(item.id);
                    setMobileOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-bold border-2 transition-all cursor-pointer ${
                    isActive
                      ? 'bg-[#FFE135] text-[#111111] border-[#111111] shadow-[3px_3px_0px_#111111] -translate-x-0.5 -translate-y-0.5'
                      : item.highlight
                      ? 'bg-[#FF6B35]/15 text-[#111111] border-transparent hover:border-[#111111] hover:bg-[#FF6B35]/25'
                      : 'bg-transparent text-[#111111]/80 border-transparent hover:border-[#111111] hover:bg-[#FAF8F2]'
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <Icon className="w-4 h-4 stroke-[2.4]" />
                    {item.label}
                  </span>
                  {item.id === 'crisis' && activeCrisesCount > 0 && (
                    <span className="px-2 py-0.5 text-[10px] font-extrabold bg-[#FF5D8F] text-white border border-[#111111] rounded-full">
                      {activeCrisesCount}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Bottom Status Card */}
        <div className="p-4 border-t-[3px] border-[#111111] bg-[#FAF8F2]">
          <div className="p-3 rounded-xl bg-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111]">
            <div className="flex items-center justify-between text-xs font-bold">
              <span className="text-[#111111]/70">LIVE STATUS</span>
              <span className="inline-flex items-center gap-1 text-[#10B981]">
                <span className="w-2 h-2 rounded-full bg-[#10B981] animate-pulse" />
                DAY 1 ACTIVE
              </span>
            </div>
            <div className="mt-2 pt-2 border-t border-[#111111]/15 flex items-center justify-between text-xs">
              <span className="font-semibold">Planning Budget</span>
              <span className="font-mono-num font-bold text-[#7C3AED]">
                {remainingBudget !== null && remainingBudget !== undefined
                  ? formatINR(remainingBudget)
                  : 'Unavailable'}
              </span>
            </div>
          </div>
        </div>
      </aside>

      {/* Mobile Backdrop */}
      {mobileOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Bar */}
        <header className="hidden lg:flex items-center justify-between px-8 py-4 bg-white border-b-[3px] border-[#111111] sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <NeoBadge color="bg-[#FFE135] text-[#111111]">TECHPULSE 2026</NeoBadge>
            <span className="text-sm font-bold text-[#111111]/70">
              5,000 Attendees • 10 Venues • 50 Volunteers • 30 Events
            </span>
          </div>
          <div className="flex items-center gap-3">
            <NeoButton variant="white" size="sm" onClick={onSwitchToStudent}>
              Student Portal
            </NeoButton>
            <NeoButton variant="orange" size="sm" onClick={() => setActivePage('crisis')}>
              <AlertTriangle className="w-4 h-4" />
              Report Crisis
            </NeoButton>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
