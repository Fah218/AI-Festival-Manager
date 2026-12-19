import React from 'react';
import { Bell, CheckCheck } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge, SectionHeader } from '../../components/NeoUI';

export default function StudentNotifications({ notifications, onMarkAllRead }) {
  return (
    <div className="space-y-6 max-w-4xl mx-auto">
      <SectionHeader
        title="Schedule & Crisis Alerts"
        subtitle="Real-time notifications for event rescheduling, venue changes, and cancellations."
        action={
          <NeoButton variant="white" size="sm" onClick={onMarkAllRead}>
            <CheckCheck className="w-4 h-4" />
            Mark All Read
          </NeoButton>
        }
      />

      <div className="space-y-3">
        {notifications.map((n) => (
          <NeoCard
            key={n.id}
            color={n.unread ? 'bg-[#FFE135]/25' : 'bg-white'}
            className="p-5 flex items-start justify-between gap-4"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 flex-wrap">
                <NeoBadge
                  color={
                    n.type === 'Rescheduled'
                      ? 'bg-[#FF6B35] text-white'
                      : n.type === 'Cancelled'
                      ? 'bg-[#FF5D8F] text-white'
                      : 'bg-[#38BDF8]'
                  }
                >
                  {n.type}
                </NeoBadge>
                <span className="text-xs font-mono-num font-bold text-[#111111]/60">
                  {n.timestamp}
                </span>
                {n.unread && <NeoBadge color="bg-[#8B5CF6] text-white">NEW</NeoBadge>}
              </div>
              <h4 className="font-display font-bold text-lg">{n.title}</h4>
              <p className="text-sm font-medium text-[#111111]/80">{n.message}</p>
            </div>
            <Bell className="w-5 h-5 shrink-0 text-[#111111]/50" />
          </NeoCard>
        ))}
      </div>
    </div>
  );
}
