
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Lock,
  User,
  Sparkles,
  ShieldCheck,
  CalendarDays,
  MapPin,
  Eye,
  EyeOff,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useEvent } from '../context/EventContext';
import { useToast } from '../context/ToastContext';
import Button from '../components/common/Button';
import { ROLE_HOME } from '../utils/constants';
import { extractErrorMessage } from '../utils/format';

export default function LoginPage() {
  const { login } = useAuth();
  const { eventInfo } = useEvent();
  const toast = useToast();
  const navigate = useNavigate();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPwd, setShowPwd] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!username.trim() || !password) {
      setError('Enter both your username and password.');
      return;
    }

    setSubmitting(true);
    setError('');

    try {
      const user = await login(username.trim(), password);
      toast.success(`Welcome back, ${user.full_name}.`);
      const target = ROLE_HOME[user.role] || '/';
      navigate(target, { replace: true });
    } catch (err) {
      setError(extractErrorMessage(err, 'Invalid username or password.'));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-obsidian-950 bg-grid-subtle bg-grid relative flex items-center justify-center p-4 sm:p-6 overflow-hidden">
      {/* Ambient neon orbs */}
      <div className="fixed -top-32 left-1/4 h-[28rem] w-[28rem] rounded-full bg-neon-purple/20 blur-[140px] pointer-events-none" />
      <div className="fixed -bottom-32 right-1/4 h-[28rem] w-[28rem] rounded-full bg-neon-blue/20 blur-[140px] pointer-events-none" />

      <div className="relative z-10 w-full max-w-md">
        {/* Official Branding */}
        <div className="text-center mb-8">
          <div className="inline-flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-neon-purple via-indigo-500 to-neon-cyan p-[2px] shadow-glow-purple mb-4">
            <div className="h-full w-full rounded-[14px] bg-obsidian-950 flex items-center justify-center">
              <Sparkles className="h-8 w-8 text-purple-300" />
            </div>
          </div>

          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-cyan-300/90">
            Ellenki College of Engineering and Technology
          </p>

          <h1 className="mt-2 font-display text-4xl font-bold tracking-tight neon-gradient-text">
            FRESHWAVE 2K27
          </h1>

          <p className="mt-1 text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
            {eventInfo?.tagline || 'THE ULTIMATE FRESHERS EXPERIENCE'}
          </p>

          <div className="mt-4 inline-flex flex-wrap items-center justify-center gap-3 text-[11px] text-slate-400">
            <span className="inline-flex items-center gap-1">
              <CalendarDays className="h-3.5 w-3.5 text-purple-400" />
              {eventInfo?.event_date}
            </span>

            <span className="inline-flex items-center gap-1">
              <MapPin className="h-3.5 w-3.5 text-cyan-400" />
              {eventInfo?.venue}
            </span>
          </div>
        </div>

        {/* Login Card */}
        <div className="glass-panel neon-border-glow p-6 sm:p-8">
          <div className="mb-6">
            <h2 className="font-display text-xl font-bold text-white">
              Staff Sign In
            </h2>

            <p className="text-xs text-slate-400 mt-1">
              Authorized portal for Administrators, Registration Operators, and Gate Staff.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label
                htmlFor="login-username"
                className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5"
              >
                Username
              </label>

              <div className="relative">
                <User className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />

                <input
                  id="login-username"
                  type="text"
                  autoComplete="username"
                  autoCapitalize="none"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="Enter your staff username"
                  className="w-full rounded-xl bg-obsidian-900/90 border border-slate-700/70 focus:border-neon-purple/70 focus:ring-2 focus:ring-neon-purple/40 pl-10 pr-4 py-3 text-sm text-white placeholder:text-slate-500 outline-none transition-colors"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5"
              >
                Password
              </label>

              <div className="relative">
                <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />

                <input
                  id="login-password"
                  type={showPwd ? 'text' : 'password'}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter your password"
                  className="w-full rounded-xl bg-obsidian-900/90 border border-slate-700/70 focus:border-neon-purple/70 focus:ring-2 focus:ring-neon-purple/40 pl-10 pr-11 py-3 text-sm text-white placeholder:text-slate-500 outline-none transition-colors"
                />

                <button
                  type="button"
                  onClick={() => setShowPwd((v) => !v)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-200 p-1"
                  aria-label={showPwd ? 'Hide password' : 'Show password'}
                >
                  {showPwd ? (
                    <EyeOff className="h-4 w-4" />
                  ) : (
                    <Eye className="h-4 w-4" />
                  )}
                </button>
              </div>
            </div>

            {error ? (
              <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-xs font-medium text-rose-200">
                {error}
              </div>
            ) : null}

            <Button
              type="submit"
              size="lg"
              loading={submitting}
              className="w-full mt-2"
            >
              Sign In to Dashboard
            </Button>
          </form>

          <div className="mt-6 pt-4 border-t border-slate-800/80 flex items-center justify-center gap-2 text-[11px] text-slate-500">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-400/80" />
            Protected by JWT authentication &amp; role-based access control
          </div>
        </div>
      </div>
    </div>
  );
}
