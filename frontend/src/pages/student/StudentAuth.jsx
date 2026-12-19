import React, { useState } from 'react';
import { Zap, ArrowRight, UserPlus, LogIn, Shield } from 'lucide-react';
import { NeoCard, NeoButton, NeoBadge } from '../../components/NeoUI';

export default function StudentAuth({ onLogin, onSwitchToOrganizer }) {
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [rollNo, setRollNo] = useState('');
  const [password, setPassword] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    onLogin({
      name: mode === 'signup' && name.trim() ? name.trim() : 'Riya Sharma',
      email: email.trim() || 'riya.sharma@college.edu',
      rollNo: rollNo.trim() || 'CS2026-042',
    });
  };

  return (
    <div className="min-h-screen bg-[#FAF8F2] flex flex-col justify-between p-4 sm:p-8">
      {/* Top Bar */}
      <div className="max-w-5xl w-full mx-auto flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="w-10 h-10 rounded-xl bg-[#8B5CF6] text-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111] flex items-center justify-center">
            <Zap className="w-6 h-6" />
          </div>
          <div>
            <span className="font-display font-bold text-xl">FESTIVAL.AI</span>
            <NeoBadge color="bg-[#FFE135]" className="ml-2">STUDENT PORTAL</NeoBadge>
          </div>
        </div>
        <NeoButton variant="white" size="sm" onClick={onSwitchToOrganizer}>
          <Shield className="w-4 h-4" />
          Organizer View
        </NeoButton>
      </div>

      {/* Auth Card */}
      <div className="max-w-md w-full mx-auto my-8">
        <NeoCard className="p-6 sm:p-8 bg-white">
          <div className="flex gap-2 mb-6">
            <button
              type="button"
              onClick={() => setMode('login')}
              className={`flex-1 neo-btn py-2.5 rounded-xl text-sm ${
                mode === 'login' ? 'bg-[#FFE135] text-[#111111]' : 'bg-[#FAF8F2] text-[#111111]/70'
              }`}
            >
              <LogIn className="w-4 h-4" />
              Login
            </button>
            <button
              type="button"
              onClick={() => setMode('signup')}
              className={`flex-1 neo-btn py-2.5 rounded-xl text-sm ${
                mode === 'signup' ? 'bg-[#8B5CF6] text-white' : 'bg-[#FAF8F2] text-[#111111]/70'
              }`}
            >
              <UserPlus className="w-4 h-4" />
              Sign Up
            </button>
          </div>

          <h2 className="font-display text-2xl font-bold mb-1">
            {mode === 'login' ? 'Welcome back, Festgoer!' : 'Create Student Pass'}
          </h2>
          <p className="text-xs font-semibold text-[#111111]/70 mb-5">
            {mode === 'login'
              ? 'Sign in to discover 30 events, book seats, and get live schedule alerts.'
              : 'Register with your college email to join TechPulse & Culture Fest 2026.'}
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <>
                <div>
                  <label className="block text-xs font-extrabold uppercase mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g., Riya Sharma"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="neo-input w-full px-3.5 py-2.5 rounded-xl text-sm font-semibold"
                  />
                </div>
                <div>
                  <label className="block text-xs font-extrabold uppercase mb-1">College Roll / ID</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g., CS2026-042"
                    value={rollNo}
                    onChange={(e) => setRollNo(e.target.value)}
                    className="neo-input w-full px-3.5 py-2.5 rounded-xl text-sm font-semibold"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-extrabold uppercase mb-1">College Email</label>
              <input
                type="email"
                required
                placeholder="you@college.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="neo-input w-full px-3.5 py-2.5 rounded-xl text-sm font-semibold"
              />
            </div>

            <div>
              <label className="block text-xs font-extrabold uppercase mb-1">Password</label>
              <input
                type="password"
                required
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="neo-input w-full px-3.5 py-2.5 rounded-xl text-sm font-semibold"
              />
            </div>

            <NeoButton type="submit" variant="primary" size="lg" className="w-full">
              {mode === 'login' ? 'Enter Student Portal' : 'Create Pass & Enter'}
              <ArrowRight className="w-4 h-4" />
            </NeoButton>
          </form>

          <div className="mt-5 pt-4 border-t-2 border-[#111111]/15 text-center">
            <button
              type="button"
              onClick={() =>
                onLogin({
                  name: 'Riya Sharma',
                  email: 'riya.sharma@college.edu',
                  rollNo: 'CS2026-042',
                })
              }
              className="text-xs font-extrabold text-[#7C3AED] underline hover:text-[#111111] cursor-pointer"
            >
              Quick Demo Login (Riya Sharma • CS2026-042)
            </button>
          </div>
        </NeoCard>
      </div>

      <div className="text-center text-xs font-bold text-[#111111]/60">
        TechPulse &amp; Culture Fest 2026 • 5,000 Attendees • 30 Events • 10 Venues
      </div>
    </div>
  );
}
