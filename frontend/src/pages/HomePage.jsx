import React, { useEffect, useState } from 'react';
import {
  Zap,
  Shield,
  Ticket,
  Sparkles,
  Calendar,
  MapPin,
  Users,
  ArrowRight,
  Music,
  Cpu,
  Bot,
  CheckCircle2,
  Sliders,
  AlertTriangle,
  Wallet,
} from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge } from '../components/NeoUI';
import { INITIAL_EVENTS, INITIAL_VENUES, FESTIVAL_META } from '../data/festivalData';

function AnimatedCounter({ target, suffix = '', prefix = '' }) {
  const [count, setCount] = useState(0);

  useEffect(() => {
    let start = 0;
    const duration = 1200;
    const stepTime = 20;
    const steps = duration / stepTime;
    const increment = target / steps;

    const timer = setInterval(() => {
      start += increment;
      if (start >= target) {
        setCount(target);
        clearInterval(timer);
      } else {
        setCount(Math.floor(start));
      }
    }, stepTime);

    return () => clearInterval(timer);
  }, [target]);

  return (
    <span className="font-mono-num font-bold">
      {prefix}
      {count.toLocaleString('en-IN')}
      {suffix}
    </span>
  );
}

export default function HomePage({ onOpenOrganizer, onOpenStudent }) {
  const [activeAiStep, setActiveAiStep] = useState(0);

  useEffect(() => {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
          }
        });
      },
      { threshold: 0.05, rootMargin: '0px 0px -40px 0px' }
    );

    document
      .querySelectorAll('.reveal-section, .reveal-left, .reveal-right')
      .forEach((el) => observer.observe(el));

    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveAiStep((prev) => (prev + 1) % 4);
    }, 2200);
    return () => clearInterval(interval);
  }, []);

  const marqueeEvents = [...INITIAL_EVENTS.slice(0, 8), ...INITIAL_EVENTS.slice(0, 8)];
  const featuredEvents = INITIAL_EVENTS.slice(0, 6);

  const aiSteps = [
    {
      title: '1. Analysing Crisis',
      desc: 'AI parses natural-language alerts like rain closures or speaker dropouts.',
      icon: AlertTriangle,
      color: 'bg-[#FF5D8F] text-white',
    },
    {
      title: '2. Checking Resources',
      desc: 'Deterministic engine checks venue capacity, volunteer shifts, and ₹5L budget.',
      icon: Sliders,
      color: 'bg-[#FFE135] text-[#111111]',
    },
    {
      title: '3. Adjusting Schedules',
      desc: 'Finds conflict-free slots while keeping completed events locked.',
      icon: Calendar,
      color: 'bg-[#8B5CF6] text-white',
    },
    {
      title: '4. Applying Approved Changes',
      desc: 'Updates timetable, notifies students, and logs every decision.',
      icon: CheckCircle2,
      color: 'bg-[#34D399] text-[#111111]',
    },
  ];

  const storySteps = [
    {
      side: 'left',
      badge: '01 • EVENT PLANNING',
      title: '30 Events Scheduled Without Clashes',
      desc: 'From Opening Keynotes to RoboWars and EDM Night, every session is mapped across 3 days with strict time-slot and speaker-availability validation.',
      icon: Calendar,
      color: 'bg-[#FFE135]',
    },
    {
      side: 'right',
      badge: '02 • RESOURCE ALLOCATION',
      title: '10 Venues, 50 Volunteers & ₹5L Budget',
      desc: 'Indoor auditoriums, outdoor stages, and student volunteers are matched by capacity and role—keeping total spend strictly within the ₹5,00,000 cap.',
      icon: Wallet,
      color: 'bg-[#34D399]',
    },
    {
      side: 'left',
      badge: '03 • AI CRISIS MANAGEMENT',
      title: 'Adapt in Seconds, Never Guess',
      desc: 'When a venue closes or a sponsor withdraws, AI interprets the disruption and our deterministic solver computes the safest alternative.',
      icon: Bot,
      color: 'bg-[#8B5CF6] text-white',
    },
  ];

  return (
    <div className="min-h-screen bg-[#FAF8F2] text-[#111111] scroll-smooth">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-white border-b-[3px] border-[#111111]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between gap-4">
          <a href="#top" className="flex items-center gap-2.5">
            <div className="w-10 h-10 rounded-xl bg-[#8B5CF6] text-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111] flex items-center justify-center">
              <Zap className="w-6 h-6" />
            </div>
            <div>
              <span className="font-display font-bold text-xl tracking-tight">FESTIVAL.AI</span>
              <NeoBadge color="bg-[#FFE135]" className="ml-2 hidden sm:inline-flex">
                2026
              </NeoBadge>
            </div>
          </a>

          <nav className="hidden md:flex items-center gap-6 text-sm font-bold">
            <a href="#ai-flow" className="hover:text-[#8B5CF6] transition-colors">
              AI Workflow
            </a>
            <a href="#story" className="hover:text-[#8B5CF6] transition-colors">
              How It Works
            </a>
            <a href="#events" className="hover:text-[#8B5CF6] transition-colors">
              Lineup
            </a>
          </nav>

          <div className="flex items-center gap-2.5">
            <NeoButton variant="white" size="sm" onClick={onOpenOrganizer}>
              <Shield className="w-4 h-4" />
              <span className="hidden sm:inline">Organizer View</span>
            </NeoButton>
            <NeoButton variant="yellow" size="sm" onClick={onOpenStudent}>
              <Ticket className="w-4 h-4" />
              <span>Student Events</span>
            </NeoButton>
          </div>
        </div>
      </header>

      {/* Light Cream Hero Section with Net Grid Background */}
      <section id="top" className="relative overflow-hidden border-b-[3px] border-[#111111] neo-grid-net">
        <div className="hidden lg:flex absolute top-14 left-10 w-14 h-14 rounded-2xl bg-[#8B5CF6] text-white border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-slow">
          <Music className="w-7 h-7" />
        </div>
        <div className="hidden lg:flex absolute bottom-16 right-12 w-16 h-16 rounded-2xl bg-[#FF6B35] text-white border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-reverse">
          <Cpu className="w-8 h-8" />
        </div>

        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-14 sm:py-20 text-center relative z-10">
          <NeoBadge color="bg-[#FFE135]" className="mb-5 text-xs sm:text-sm px-3.5 py-1">
            <Sparkles className="w-4 h-4 text-[#111111]" />
            {FESTIVAL_META.name} • {FESTIVAL_META.dates}
          </NeoBadge>

          {/* Prominent Hero Statement */}
          <div className="max-w-4xl mx-auto bg-white border-[3px] border-[#111111] shadow-[7px_7px_0px_#111111] rounded-2xl p-6 sm:p-10">
            <h1 className="font-display text-2xl sm:text-4xl lg:text-5xl font-bold tracking-tight leading-[1.08]">
              “30 events, 10 venues, 50 volunteers, and 5,000 students —{' '}
              <span className="inline-block bg-[#FFE135] px-2.5 py-0.5 rounded-lg border-2 border-[#111111]">
                orchestrated with zero guesswork.
              </span>
              ”
            </h1>
            <div className="mt-4 text-sm font-extrabold uppercase tracking-widest text-[#7C3AED]">
              — Festival Command
            </div>
          </div>

          {/* Animated Counters */}
          <div className="mt-8 grid grid-cols-2 sm:grid-cols-4 gap-3 max-w-4xl mx-auto">
            {[
              { label: 'Students', value: 5000, bg: 'bg-[#FFE135]' },
              { label: 'Events', value: 30, bg: 'bg-[#8B5CF6] text-white' },
              { label: 'Venues', value: 10, bg: 'bg-[#34D399]' },
              { label: 'Volunteers', value: 50, bg: 'bg-[#FF6B35] text-white' },
            ].map((stat) => (
              <NeoCard key={stat.label} interactive color={stat.bg} className="p-3.5 text-center">
                <div className="text-2xl sm:text-3xl">
                  <AnimatedCounter target={stat.value} />
                </div>
                <div className="text-xs font-extrabold uppercase tracking-wider mt-0.5">
                  {stat.label}
                </div>
              </NeoCard>
            ))}
          </div>

          {/* Two Prominent Portal Cards */}
          <div id="portals" className="mt-10 grid grid-cols-1 md:grid-cols-2 gap-6 max-w-4xl mx-auto text-left">
            <NeoCard
              interactive
              onClick={onOpenOrganizer}
              color="bg-white"
              className="p-6 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="w-11 h-11 rounded-xl bg-[#8B5CF6] text-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111] flex items-center justify-center">
                    <Shield className="w-6 h-6" />
                  </div>
                  <NeoBadge color="bg-[#FF6B35] text-white">COMMAND CENTER</NeoBadge>
                </div>
                <h2 className="font-display text-2xl font-bold">Organizer View</h2>
                <p className="text-sm font-medium text-[#111111]/75 mt-1.5">
                  Manage events, venues, volunteers, ₹5L budget, and resolve live crises.
                </p>
              </div>
              <div className="mt-5">
                <NeoButton variant="primary" size="md" className="w-full">
                  Open Organizer Dashboard <ArrowRight className="w-4 h-4" />
                </NeoButton>
              </div>
            </NeoCard>

            <NeoCard
              interactive
              onClick={onOpenStudent}
              color="bg-white"
              className="p-6 flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <div className="w-11 h-11 rounded-xl bg-[#34D399] text-[#111111] border-2 border-[#111111] shadow-[3px_3px_0px_#111111] flex items-center justify-center">
                    <Ticket className="w-6 h-6" />
                  </div>
                  <NeoBadge color="bg-[#FFE135]">STUDENT PASS</NeoBadge>
                </div>
                <h2 className="font-display text-2xl font-bold">Student Events</h2>
                <p className="text-sm font-medium text-[#111111]/75 mt-1.5">
                  Sign in to discover 30 events, reserve seats, and track live timetable alerts.
                </p>
              </div>
              <div className="mt-5">
                <NeoButton variant="mint" size="md" className="w-full">
                  Enter Student Portal <ArrowRight className="w-4 h-4" />
                </NeoButton>
              </div>
            </NeoCard>
          </div>
        </div>
      </section>

      {/* AI Agent Interactive Workflow */}
      <section id="ai-flow" className="bg-white border-b-[3px] border-[#111111] py-16 reveal-section">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <NeoBadge color="bg-[#8B5CF6] text-white" className="mb-2">
              LIVE AI + DETERMINISTIC ENGINE
            </NeoBadge>
            <h2 className="font-display text-3xl sm:text-4xl font-bold">
              How the AI Agent Guides Every Decision
            </h2>
          </div>

          <div className="relative grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {aiSteps.map((step, idx) => {
              const Icon = step.icon;
              const isActive = activeAiStep === idx;
              return (
                <NeoCard
                  key={step.title}
                  onClick={() => setActiveAiStep(idx)}
                  color={isActive ? step.color : 'bg-[#FAF8F2]'}
                  className={`p-5 cursor-pointer transition-all ${
                    isActive ? 'scale-[1.03]' : 'opacity-85 hover:opacity-100'
                  }`}
                >
                  <div className="w-10 h-10 rounded-xl bg-[#111111] text-white flex items-center justify-center mb-3">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="font-display font-bold text-lg">{step.title}</h3>
                  <p className="text-xs font-semibold mt-1.5 opacity-90">{step.desc}</p>
                </NeoCard>
              );
            })}
          </div>

          {/* Animated SVG Connection Bar */}
          <div className="hidden lg:flex items-center justify-center mt-6">
            <svg width="680" height="28" viewBox="0 0 680 28" className="overflow-visible">
              <line
                x1="20"
                y1="14"
                x2="660"
                y2="14"
                stroke="#111111"
                strokeWidth="3"
                className="animate-dash"
              />
              <circle cx="20" cy="14" r="6" fill="#FF5D8F" stroke="#111111" strokeWidth="2" />
              <circle cx="233" cy="14" r="6" fill="#FFE135" stroke="#111111" strokeWidth="2" />
              <circle cx="446" cy="14" r="6" fill="#8B5CF6" stroke="#111111" strokeWidth="2" />
              <circle cx="660" cy="14" r="6" fill="#34D399" stroke="#111111" strokeWidth="2" />
            </svg>
          </div>
        </div>
      </section>

      {/* Alternating Left/Right Storytelling */}
      <section id="story" className="max-w-5xl mx-auto px-4 sm:px-6 py-16 space-y-8">
        {storySteps.map((item) => {
          const Icon = item.icon;
          const isLeft = item.side === 'left';
          return (
            <div
              key={item.badge}
              className={`flex flex-col md:flex-row items-center gap-6 ${
                isLeft ? 'reveal-left' : 'md:flex-row-reverse reveal-right'
              }`}
            >
              <div className="w-20 h-20 rounded-2xl bg-[#111111] text-[#FFE135] border-[3px] border-[#111111] shadow-[5px_5px_0px_#8B5CF6] flex items-center justify-center shrink-0">
                <Icon className="w-9 h-9" />
              </div>
              <NeoCard color={item.color} className="p-6 flex-1">
                <NeoBadge color="bg-white text-[#111111]" className="mb-2">
                  {item.badge}
                </NeoBadge>
                <h3 className="font-display text-2xl font-bold">{item.title}</h3>
                <p className="text-sm font-semibold mt-2 opacity-90">{item.desc}</p>
              </NeoCard>
            </div>
          );
        })}
      </section>

      {/* Horizontally Scrolling Event Marquee */}
      <section className="py-10 bg-[#FFE135] border-y-[3px] border-[#111111] overflow-hidden marquee-wrapper">
        <div className="marquee-track gap-4 px-4">
          {marqueeEvents.map((ev, idx) => (
            <div
              key={`${ev.id}-${idx}`}
              onClick={onOpenStudent}
              className="w-72 shrink-0 neo-card rounded-xl p-4 bg-white cursor-pointer hover:-translate-y-1 transition-transform"
            >
              <div className="flex items-center justify-between mb-2">
                <NeoBadge color="bg-[#8B5CF6] text-white">{ev.category}</NeoBadge>
                <span className="font-mono-num text-xs font-bold">{ev.id}</span>
              </div>
              <div className="font-display font-bold text-base truncate">{ev.name}</div>
              <div className="text-xs font-semibold text-[#111111]/70 mt-1">{ev.timeSlot}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Featured Events with 3D Flip Cards */}
      <section id="events" className="max-w-7xl mx-auto px-4 sm:px-6 py-16 reveal-section">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4 mb-8">
          <div>
            <NeoBadge color="bg-[#FF6B35] text-white" className="mb-2">
              HOVER TO FLIP
            </NeoBadge>
            <h2 className="font-display text-3xl sm:text-4xl font-bold">Featured Festival Lineup</h2>
          </div>
          <NeoButton variant="yellow" size="sm" onClick={onOpenStudent}>
            Explore All 30 Events <ArrowRight className="w-4 h-4" />
          </NeoButton>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {featuredEvents.map((ev) => {
            const venue = INITIAL_VENUES.find((v) => v.id === ev.venueId);
            return (
              <div key={ev.id} className="flip-card h-56 cursor-pointer" onClick={onOpenStudent}>
                <div className="flip-card-inner">
                  <div className="flip-card-front neo-card rounded-xl p-5 bg-white flex flex-col justify-between">
                    <div className="flex items-center justify-between">
                      <NeoBadge color="bg-[#FFE135]">{ev.category}</NeoBadge>
                      <span className="font-mono-num text-xs font-bold text-[#7C3AED]">{ev.id}</span>
                    </div>
                    <div>
                      <h3 className="font-display text-xl font-bold leading-snug">{ev.name}</h3>
                      <p className="text-xs font-semibold text-[#111111]/70 mt-1">By {ev.speaker}</p>
                    </div>
                    <div className="text-xs font-bold text-[#111111]/75 flex items-center gap-2">
                      <Calendar className="w-3.5 h-3.5 text-[#8B5CF6]" /> {ev.timeSlot}
                    </div>
                  </div>

                  <div className="flip-card-back neo-card rounded-xl p-5 bg-[#8B5CF6] text-white flex flex-col justify-between">
                    <div className="flex items-center justify-between">
                      <NeoBadge color="bg-[#FFE135] text-[#111111]">{ev.status}</NeoBadge>
                      <Users className="w-5 h-5" />
                    </div>
                    <div className="space-y-2 text-sm font-bold">
                      <div className="flex items-center gap-2">
                        <MapPin className="w-4 h-4 text-[#FFE135]" />
                        <span>{venue?.name}</span>
                      </div>
                      <div className="text-xs text-white/90">
                        Capacity: {venue?.capacity} seats • {ev.volunteersCount} Volunteers
                      </div>
                    </div>
                    <div className="text-xs font-extrabold uppercase tracking-wider text-[#FFE135] flex items-center gap-1">
                      Click to Register <ArrowRight className="w-3.5 h-3.5" />
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-[#111111] text-white py-10">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-[#FFE135] text-[#111111] flex items-center justify-center font-bold">
              <Zap className="w-5 h-5" />
            </div>
            <span className="font-display font-bold text-lg">FESTIVAL.AI</span>
          </div>
          <p className="text-xs font-semibold text-white/70 text-center">
            AI Festival Crisis Manager • 5,000 Attendees • 30 Events • 10 Venues • ₹5 Lakh Budget
          </p>
          <div className="flex gap-3 text-xs font-bold">
            <button onClick={onOpenOrganizer} className="hover:text-[#FFE135] cursor-pointer">
              Organizer
            </button>
            <span>•</span>
            <button onClick={onOpenStudent} className="hover:text-[#34D399] cursor-pointer">
              Student Portal
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
