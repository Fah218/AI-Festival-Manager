import React from 'react';

export function NeoCard({ children, className = '', interactive = false, color = 'bg-white', onClick }) {
  return (
    <div
      onClick={onClick}
      className={`neo-card rounded-xl ${interactive ? 'neo-card-interactive cursor-pointer' : ''} ${color} ${className}`}
    >
      {children}
    </div>
  );
}

export function NeoButton({
  children,
  variant = 'primary',
  size = 'md',
  className = '',
  onClick,
  disabled = false,
  type = 'button',
}) {
  const variants = {
    primary: 'bg-[#8B5CF6] text-white hover:bg-[#7C3AED]',
    yellow: 'bg-[#FFE135] text-[#111111] hover:bg-[#FFD700]',
    orange: 'bg-[#FF6B35] text-white hover:bg-[#F4511E]',
    mint: 'bg-[#34D399] text-[#111111] hover:bg-[#10B981]',
    white: 'bg-white text-[#111111] hover:bg-[#FAF8F2]',
    dark: 'bg-[#111111] text-white hover:bg-[#27272A]',
    danger: 'bg-[#FF5D8F] text-white hover:bg-[#E11D48]',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-xs rounded-lg',
    md: 'px-4 py-2 text-sm rounded-xl',
    lg: 'px-5 py-3 text-base rounded-xl',
  };

  return (
    <button
      type={type}
      disabled={disabled}
      onClick={onClick}
      className={`neo-btn inline-flex items-center justify-center gap-2 ${variants[variant]} ${sizes[size]} ${className}`}
    >
      {children}
    </button>
  );
}

export function NeoBadge({ children, color = 'bg-[#FFE135] text-[#111111]', className = '' }) {
  return (
    <span className={`neo-badge inline-flex items-center gap-1 px-2.5 py-0.5 text-xs rounded-md ${color} ${className}`}>
      {children}
    </span>
  );
}

export function StatCard({ title, value, subtitle, icon: Icon, bg = 'bg-white', badgeText, badgeColor }) {
  return (
    <NeoCard color={bg} interactive className="p-4 flex flex-col justify-between">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-extrabold uppercase tracking-wider text-[#111111]/80">
          {title}
        </span>
        {Icon && (
          <div className="w-9 h-9 rounded-lg bg-[#111111] text-white flex items-center justify-center shrink-0">
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      <div className="mt-3">
        <div className="font-display text-2xl sm:text-3xl font-bold text-[#111111] leading-none">
          {value}
        </div>
        <div className="mt-2 flex items-center justify-between gap-2 flex-wrap">
          <span className="text-xs font-semibold text-[#111111]/75">{subtitle}</span>
          {badgeText && <NeoBadge color={badgeColor}>{badgeText}</NeoBadge>}
        </div>
      </div>
    </NeoCard>
  );
}

export function SectionHeader({ title, subtitle, action }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
      <div>
        <h2 className="font-display text-2xl sm:text-3xl font-bold text-[#111111]">{title}</h2>
        {subtitle && <p className="text-sm font-medium text-[#111111]/70 mt-0.5">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
