import React, { useState } from 'react';
import { Zap, ArrowRight, UserPlus, LogIn, Shield, AlertCircle, Music, Cpu, Ticket, Sparkles } from 'lucide-react';
import { NeoCard, NeoButton } from '../../components/NeoUI';
import { loginStudent, signupStudent } from '../../api/auth';

export default function StudentAuth({ onLogin, onSwitchToOrganizer }) {
  const [mode, setMode] = useState('login'); // 'login' | 'signup'
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [rollNo, setRollNo] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const data =
        mode === 'signup'
          ? await signupStudent({ name, email, rollNo, password })
          : await loginStudent({ email, password });

      onLogin({
        id: data.student.id,
        name: data.student.name,
        email: data.student.email,
        rollNo: data.student.roll_no,
        token: data.token,
      });
    } catch (err) {
      setError(err.message || 'Unable to authenticate. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen neo-grid-net relative overflow-hidden flex flex-col justify-between p-4 sm:p-8">
      {/* Floating Background Icons */}
      <div className="hidden md:flex absolute top-24 left-12 w-14 h-14 rounded-2xl bg-[#8B5CF6] text-white border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-slow pointer-events-none">
        <Music className="w-7 h-7" />
      </div>
      <div className="hidden md:flex absolute bottom-24 left-20 w-12 h-12 rounded-2xl bg-[#FFE135] text-[#111111] border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-reverse pointer-events-none">
        <Ticket className="w-6 h-6" />
      </div>
      <div className="hidden md:flex absolute top-28 right-16 w-14 h-14 rounded-2xl bg-[#FF6B35] text-white border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-reverse pointer-events-none">
        <Cpu className="w-7 h-7" />
      </div>
      <div className="hidden md:flex absolute bottom-20 right-14 w-12 h-12 rounded-2xl bg-[#34D399] text-[#111111] border-[3px] border-[#111111] shadow-[4px_4px_0px_#111111] items-center justify-center animate-float-slow pointer-events-none">
        <Sparkles className="w-6 h-6" />
      </div>

      {/* Top Bar */}
      <div className="max-w-5xl w-full mx-auto flex items-center justify-between relative z-10">
        <div className="flex items-center gap-2.5">
          <div className="w-10 h-10 rounded-xl bg-[#8B5CF6] text-white border-2 border-[#111111] shadow-[3px_3px_0px_#111111] flex items-center justify-center">
            <Zap className="w-6 h-6" />
          </div>
          <span className="font-display font-bold text-xl">FESTIVAL.AI</span>
        </div>
        <NeoButton variant="white" size="sm" onClick={onSwitchToOrganizer}>
          <Shield className="w-4 h-4" />
          Organizer View
        </NeoButton>
      </div>

      {/* Auth Card */}
      <div className="max-w-md w-full mx-auto my-8 relative z-10">
        <NeoCard className="p-6 sm:p-8 bg-white">
          <div className="flex gap-2 mb-6">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`flex-1 neo-btn py-2.5 rounded-xl text-sm ${
                mode === 'login' ? 'bg-[#FFE135] text-[#111111]' : 'bg-[#FAF8F2] text-[#111111]/70'
              }`}
            >
              <LogIn className="w-4 h-4" />
              Login
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('signup');
                setError('');
              }}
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

          {error && (
            <div className="mb-4 p-3 rounded-xl bg-[#FF5D8F]/15 border-2 border-[#111111] flex items-center gap-2 text-xs font-bold text-[#111111]">
              <AlertCircle className="w-4 h-4 text-[#E11D48] shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'signup' && (
              <>
                <div>
                  <label className="block text-xs font-extrabold uppercase mb-1">Full Name</label>
                  <input
                    type="text"
                    required
                    minLength={2}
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
                    minLength={2}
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
                minLength={6}
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="neo-input w-full px-3.5 py-2.5 rounded-xl text-sm font-semibold"
              />
            </div>

            <NeoButton type="submit" variant="primary" size="lg" className="w-full" disabled={loading}>
              {loading
                ? 'Please wait...'
                : mode === 'login'
                ? 'Enter Student Portal'
                : 'Create Pass & Enter'}
              <ArrowRight className="w-4 h-4" />
            </NeoButton>
          </form>
        </NeoCard>
      </div>

      <div className="text-center text-xs font-bold text-[#111111]/60">
        TechPulse &amp; Culture Fest 2026 • 5,000 Attendees • 30 Events • 10 Venues
      </div>
    </div>
  );
}
