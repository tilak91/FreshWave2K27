import React from 'react';

export function Input({ label, error, hint, icon: Icon, className = '', id, ...props }) {
  const inputId = id || (label ? `input-${label.toLowerCase().replace(/\s+/g, '-')}` : undefined);
  return (
    <div className={`w-full ${className}`}>
      {label ? (
        <label htmlFor={inputId} className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
          {label}
        </label>
      ) : null}
      <div className="relative">
        {Icon ? (
          <Icon className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        ) : null}
        <input
          id={inputId}
          className={`w-full rounded-xl bg-obsidian-900/90 border text-sm text-slate-100 placeholder:text-slate-500 transition-colors focus:outline-none focus:ring-2 focus:ring-neon-purple/50 focus:border-neon-purple/70 ${
            Icon ? 'pl-10 pr-4' : 'px-4'
          } py-2.5 ${error ? 'border-rose-500/70 focus:ring-rose-500/40' : 'border-slate-700/70 hover:border-slate-600'}`}
          {...props}
        />
      </div>
      {error ? <p className="mt-1.5 text-xs font-medium text-rose-400">{error}</p> : null}
      {!error && hint ? <p className="mt-1.5 text-xs text-slate-400">{hint}</p> : null}
    </div>
  );
}

export function Select({ label, error, options = [], className = '', id, ...props }) {
  const selectId = id || (label ? `select-${label.toLowerCase().replace(/\s+/g, '-')}` : undefined);
  return (
    <div className={`w-full ${className}`}>
      {label ? (
        <label htmlFor={selectId} className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
          {label}
        </label>
      ) : null}
      <select
        id={selectId}
        className={`w-full rounded-xl bg-obsidian-900/90 border text-sm text-slate-100 px-3.5 py-2.5 transition-colors focus:outline-none focus:ring-2 focus:ring-neon-purple/50 focus:border-neon-purple/70 ${
          error ? 'border-rose-500/70' : 'border-slate-700/70 hover:border-slate-600'
        }`}
        {...props}
      >
        {options.map((opt) => {
          const val = typeof opt === 'string' ? opt : opt.value;
          const lbl = typeof opt === 'string' ? opt : opt.label;
          return (
            <option key={`${val}-${lbl}`} value={val} className="bg-obsidian-900 text-slate-100">
              {lbl}
            </option>
          );
        })}
      </select>
      {error ? <p className="mt-1.5 text-xs font-medium text-rose-400">{error}</p> : null}
    </div>
  );
}
