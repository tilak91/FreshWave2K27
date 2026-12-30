import React from 'react';

export function Card({ children, className = '', padding = 'p-5 sm:p-6' }) {
  return <div className={`glass-panel ${padding} ${className}`}>{children}</div>;
}

export function StatCard({ label, value, sublabel, icon: Icon, accent = 'purple' }) {
  const accentMap = {
    purple: 'from-neon-purple/20 to-indigo-500/10 text-purple-300 border-purple-500/30',
    blue: 'from-neon-blue/20 to-cyan-500/10 text-sky-300 border-sky-500/30',
    cyan: 'from-cyan-500/20 to-blue-500/10 text-cyan-300 border-cyan-500/30',
    emerald: 'from-emerald-500/20 to-teal-500/10 text-emerald-300 border-emerald-500/30',
    amber: 'from-amber-500/20 to-orange-500/10 text-amber-300 border-amber-500/30',
    rose: 'from-rose-500/20 to-pink-500/10 text-rose-300 border-rose-500/30',
  };

  return (
    <div className="glass-panel p-5 flex items-start justify-between gap-4 hover:border-slate-600/60 transition-colors">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-400">{label}</p>
        <p className="mt-2 font-display text-3xl font-bold tracking-tight text-white tabular-nums">
          {value}
        </p>
        {sublabel ? <p className="mt-1 text-xs text-slate-400 truncate">{sublabel}</p> : null}
      </div>
      {Icon ? (
        <div
          className={`h-11 w-11 shrink-0 rounded-xl border bg-gradient-to-br flex items-center justify-center ${accentMap[accent] || accentMap.purple}`}
        >
          <Icon className="h-5 w-5" />
        </div>
      ) : null}
    </div>
  );
}
