import React from 'react';
import { Zap, Compass, Ticket, Calendar, Bell, LogOut, Shield } from 'lucide-react';
import { NeoBadge, NeoButton } from './NeoUI';

export default function StudentLayout({
  student,
  activeTab,
  setActiveTab,
  myEventsCount,
  unreadCount,
  onLogout,
  onSwitchToOrganizer,
  children,
}) {
  const tabs = [
    { id: 'discover', label: 'Discover Events', icon: Compass },
    { id: 'my-events', label: `My Events (${myEventsCount})`, icon: Ticket },
    { id: 'timetable', label: 'Timetable', icon: Calendar },
    { id: 'notifications', label: 'Alerts', icon: Bell, badge: unreadCount },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-[#FAF8F2] text-[#111111]">
      {/* Top Navbar */}
      <header className="bg-white border-b-[3px] border-[#111111] sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#8B5CF6] text-white border-2 border-[#111111] shadow-[2px_2px_0px_#111111] flex items-center justify-center">
              <Zap className="w-5 h-5" />
            </div>
            <div>
              <span className="font-display font-bold text-lg">FESTIVAL.AI</span>
              <NeoBadge color="bg-[#FFE135]" className="ml-2 hidden sm:inline-flex">
                STUDENT PASS
              </NeoBadge>
            </div>
          </div>

          {/* Navigation Pills */}
          <nav className="flex items-center gap-2 flex-wrap">
            {tabs.map((t) => {
              const Icon = t.icon;
              const active = activeTab === t.id;
              return (
                <button
                  key={t.id}
                  onClick={() => setActiveTab(t.id)}
                  className={`neo-btn px-3 py-1.5 rounded-xl text-xs sm:text-sm ${
                    active ? 'bg-[#FFE135] text-[#111111]' : 'bg-white text-[#111111]/80 hover:bg-[#FAF8F2]'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{t.label}</span>
                  {t.badge > 0 && (
                    <span className="px-1.5 py-0.5 text-[10px] font-extrabold bg-[#FF5D8F] text-white border border-[#111111] rounded-full">
                      {t.badge}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {/* Right Actions */}
          <div className="flex items-center gap-2">
            <div className="hidden md:block text-right mr-1">
              <div className="text-xs font-extrabold leading-none">{student.name}</div>
              <div className="text-[11px] font-mono-num text-[#7C3AED] font-bold">{student.rollNo}</div>
            </div>
            <NeoButton variant="white" size="sm" onClick={onSwitchToOrganizer}>
              <Shield className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Organizer</span>
            </NeoButton>
            <NeoButton variant="dark" size="sm" onClick={onLogout}>
              <LogOut className="w-3.5 h-3.5" />
            </NeoButton>
          </div>
        </div>
      </header>

      <main className="flex-1 max-w-7xl w-full mx-auto p-4 sm:p-6 lg:p-8">{children}</main>
    </div>
  );
}
