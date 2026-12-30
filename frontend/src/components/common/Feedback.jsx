import React from 'react';
import { Loader2 } from 'lucide-react';

export function Spinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 gap-3 text-slate-400">
      <Loader2 className="h-7 w-7 animate-spin text-neon-purple" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-12 px-6 border border-dashed border-slate-700/60 rounded-2xl bg-obsidian-900/40">
      {Icon ? (
        <div className="h-12 w-12 rounded-2xl bg-obsidian-800 border border-slate-700/60 flex items-center justify-center text-slate-400 mb-3">
          <Icon className="h-6 w-6" />
        </div>
      ) : null}
      <h4 className="font-display text-base font-semibold text-white">{title}</h4>
      {description ? <p className="mt-1 text-sm text-slate-400 max-w-md">{description}</p> : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}
