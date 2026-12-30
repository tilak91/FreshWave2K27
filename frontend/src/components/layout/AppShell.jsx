import React, { useState } from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { LogOut, Menu, X } from 'lucide-react';
import BrandMark from './BrandMark';
import { useAuth } from '../../context/AuthContext';
import { useEvent } from '../../context/EventContext';
import { ROLE_LABELS } from '../../utils/constants';

export default function AppShell({ navItems = [], title, subtitle, headerActions, children }) {
  const { user, logout } = useAuth();
  const { eventInfo } = useEvent();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="min-h-screen bg-obsidian-950 bg-grid-subtle bg-grid flex flex-col lg:flex-row">
      {/* Ambient background glow */}
      <div className="no-print fixed inset-0 pointer-events-none overflow-hidden">
        <div className="absolute -top-40 -left-40 h-96 w-96 rounded-full bg-neon-purple/10 blur-[120px]" />
        <div className="absolute top-1/3 -right-40 h-96 w-96 rounded-full bg-neon-blue/10 blur-[120px]" />
      </div>

      {/* Desktop Sidebar */}
      <aside className="no-print hidden lg:flex lg:flex-col lg:w-64 lg:shrink-0 border-r border-slate-800/80 bg-obsidian-900/85 backdrop-blur-xl z-20 sticky top-0 h-screen">
        <div className="px-5 py-5 border-b border-slate-800/70">
          <BrandMark />
        </div>
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-gradient-to-r from-neon-purple/25 to-neon-blue/15 text-white border border-purple-500/35 shadow-sm'
                    : 'text-slate-400 hover:text-white hover:bg-slate-800/60 border border-transparent'
                }`
              }
            >
              {item.icon ? <item.icon className="h-4 w-4 shrink-0" /> : null}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-slate-800/70 space-y-3">
          <div className="rounded-xl bg-obsidian-850/90 border border-slate-700/50 p-3">
            <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
            <p className="text-[11px] text-slate-400 truncate mt-0.5">@{user?.username}</p>
            <p className="text-[10px] font-bold uppercase tracking-wider text-purple-300 mt-1.5">
              {ROLE_LABELS[user?.role] || user?.role}
            </p>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 rounded-xl border border-slate-700/60 bg-obsidian-800/70 hover:bg-rose-500/15 hover:border-rose-500/40 hover:text-rose-200 text-slate-300 text-sm font-semibold py-2 transition-colors"
          >
            <LogOut className="h-4 w-4" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Mobile Top Bar */}
      <header className="no-print lg:hidden sticky top-0 z-30 flex items-center justify-between px-4 py-3 bg-obsidian-900/90 backdrop-blur-xl border-b border-slate-800/80">
        <BrandMark />
        <div className="flex items-center gap-2">
          <button
            onClick={() => setMobileOpen(true)}
            className="rounded-xl p-2 bg-obsidian-800 border border-slate-700/60 text-slate-200"
            aria-label="Open navigation menu"
          >
            <Menu className="h-5 w-5" />
          </button>
        </div>
      </header>

      {/* Mobile Drawer */}
      {mobileOpen ? (
        <div className="no-print lg:hidden fixed inset-0 z-50 flex">
          <div className="fixed inset-0 bg-black/75 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <div className="relative w-72 max-w-[85vw] bg-obsidian-900 border-r border-slate-800 h-full flex flex-col z-10">
            <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800">
              <BrandMark />
              <button
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
              {navItems.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-3 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-gradient-to-r from-neon-purple/25 to-neon-blue/15 text-white border border-purple-500/35'
                        : 'text-slate-300 hover:bg-slate-800/70 border border-transparent'
                    }`
                  }
                >
                  {item.icon ? <item.icon className="h-4 w-4 shrink-0" /> : null}
                  <span>{item.label}</span>
                </NavLink>
              ))}
            </nav>
            <div className="p-4 border-t border-slate-800 space-y-3">
              <div className="text-xs">
                <p className="font-semibold text-white">{user?.full_name}</p>
                <p className="text-slate-400">
                  @{user?.username} · {ROLE_LABELS[user?.role]}
                </p>
              </div>
              <button
                onClick={handleLogout}
                className="w-full flex items-center justify-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 text-rose-200 text-sm font-semibold py-2.5"
              >
                <LogOut className="h-4 w-4" />
                Sign Out
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {/* Main Content */}
      <main className="relative z-10 flex-1 min-w-0 flex flex-col">
        <div className="no-print border-b border-slate-800/60 bg-obsidian-950/60 backdrop-blur-md px-4 sm:px-6 lg:px-8 py-4 sm:py-5">
          <div className="max-w-7xl mx-auto flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
            <div className="min-w-0">
              <h1 className="font-display text-xl sm:text-2xl font-bold tracking-tight text-white truncate">
                {title}
              </h1>
              {subtitle ? <p className="text-xs sm:text-sm text-slate-400 mt-0.5">{subtitle}</p> : null}
            </div>
            <div className="flex items-center gap-2 flex-wrap">
              {headerActions}
              <span className="hidden xl:inline-flex items-center rounded-full border border-slate-700/60 bg-obsidian-900/70 px-3 py-1 text-[11px] font-medium text-slate-300">
                {eventInfo?.venue}
              </span>
            </div>
          </div>
        </div>

        <div className="flex-1 px-4 sm:px-6 lg:px-8 py-5 sm:py-6">
          <div className="max-w-7xl mx-auto w-full">{children}</div>
        </div>
      </main>
    </div>
  );
}
