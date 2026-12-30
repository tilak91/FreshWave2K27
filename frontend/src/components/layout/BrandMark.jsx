import React from 'react';
import { Sparkles } from 'lucide-react';
import { useEvent } from '../../context/EventContext';

export default function BrandMark({ compact = false }) {
  const { eventInfo } = useEvent();
  const logoUrl = eventInfo?.branding_settings?.logo_url;

  return (
    <div className="flex items-center gap-3 min-w-0">
      <div className="relative h-10 w-10 shrink-0 rounded-xl bg-gradient-to-br from-neon-purple via-indigo-500 to-neon-cyan p-[1.5px] shadow-glow-purple">
        <div className="h-full w-full rounded-[10px] bg-obsidian-950 flex items-center justify-center overflow-hidden">
          {logoUrl ? (
            <img src={logoUrl} alt={eventInfo.event_name} className="h-full w-full object-cover" />
          ) : (
            <Sparkles className="h-5 w-5 text-purple-300" />
          )}
        </div>
      </div>
      {!compact ? (
        <div className="min-w-0">
          <p className="font-display text-sm font-bold tracking-wide text-white truncate">
            {eventInfo?.event_name || 'FRESHWAVE 2026'}
          </p>
          <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-cyan-300/90 truncate">
            Entry Management
          </p>
        </div>
      ) : null}
    </div>
  );
}
