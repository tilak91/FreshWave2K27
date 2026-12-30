import React from 'react';

const STYLES = {
  green: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  red: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
  purple: 'bg-purple-500/15 text-purple-300 border-purple-500/35',
  blue: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
  cyan: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  amber: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  slate: 'bg-slate-500/15 text-slate-300 border-slate-500/35',
};

export function Badge({ children, tone = 'slate', className = '' }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide whitespace-nowrap ${STYLES[tone] || STYLES.slate} ${className}`}
    >
      {children}
    </span>
  );
}

export function PassStatusBadge({ status }) {
  if (status === 'ACTIVE') return <Badge tone="cyan">ACTIVE</Badge>;
  if (status === 'USED') return <Badge tone="green">CHECKED IN</Badge>;
  if (status === 'REVOKED') return <Badge tone="red">REVOKED</Badge>;
  return <Badge tone="slate">{status || 'NONE'}</Badge>;
}

export function ResultBadge({ result }) {
  if (result === 'APPROVED') return <Badge tone="green">APPROVED</Badge>;
  if (result === 'ALREADY_CHECKED_IN') return <Badge tone="amber">ALREADY USED</Badge>;
  if (result === 'REVOKED') return <Badge tone="red">REVOKED</Badge>;
  if (result === 'INVALID_PASS') return <Badge tone="red">INVALID PASS</Badge>;
  if (result === 'NOT_FOUND') return <Badge tone="red">NOT FOUND</Badge>;
  return <Badge tone="slate">{result || '—'}</Badge>;
}

export function MethodBadge({ method }) {
  if (method === 'QR_SCAN') return <Badge tone="blue">QR SCAN</Badge>;
  if (method === 'MANUAL_ROLL_NUMBER') return <Badge tone="purple">MANUAL ID</Badge>;
  return <Badge tone="slate">—</Badge>;
}
