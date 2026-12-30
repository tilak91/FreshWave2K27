import React from 'react';
import { Loader2 } from 'lucide-react';

const VARIANTS = {
  primary:
    'bg-gradient-to-r from-neon-purple via-indigo-500 to-neon-blue text-white shadow-glow-purple hover:brightness-110 active:scale-[0.99] border border-purple-400/30',
  secondary:
    'bg-obsidian-800 hover:bg-obsidian-700 text-slate-100 border border-slate-700/70 hover:border-slate-500/70',
  danger:
    'bg-rose-600/90 hover:bg-rose-500 text-white border border-rose-400/30 shadow-glow-red',
  success:
    'bg-emerald-600/90 hover:bg-emerald-500 text-white border border-emerald-400/30 shadow-glow-green',
  ghost:
    'bg-transparent hover:bg-slate-800/70 text-slate-300 hover:text-white border border-transparent',
};

const SIZES = {
  sm: 'px-3 py-1.5 text-xs rounded-lg gap-1.5',
  md: 'px-4 py-2.5 text-sm rounded-xl gap-2',
  lg: 'px-5 py-3.5 text-base rounded-xl gap-2.5',
};

export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  icon: Icon,
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center font-semibold transition-all duration-150 focus:outline-none focus:ring-2 focus:ring-neon-purple/60 disabled:opacity-50 disabled:cursor-not-allowed disabled:shadow-none ${VARIANTS[variant] || VARIANTS.primary} ${SIZES[size] || SIZES.md} ${className}`}
      {...props}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin shrink-0" /> : Icon ? <Icon className="h-4 w-4 shrink-0" /> : null}
      <span>{children}</span>
    </button>
  );
}
