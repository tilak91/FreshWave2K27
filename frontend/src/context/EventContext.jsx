import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import api from '../api/client';

const DEFAULT_EVENT = {
  event_name: 'FRESHWAVE 2026',
  tagline: 'THE ULTIMATE FRESHERS EXPERIENCE',
  event_date: '2026-12-31 18:00',
  college_name: 'FreshWave Institute of Technology',
  venue: 'Main Auditorium & Campus Arena',
  pass_category: 'FRESHERS PASS',
  registration_enabled: true,
  branding_settings: {
    primary_color: '#A855F7',
    secondary_color: '#3B82F6',
    accent_color: '#06B6D4',
    logo_url: '',
    pass_footer: 'Valid physical College ID card mandatory for entry. Non-transferable.',
  },
};

const EventContext = createContext(null);

export function EventProvider({ children }) {
  const [eventInfo, setEventInfo] = useState(DEFAULT_EVENT);
  const [loaded, setLoaded] = useState(false);

  const refreshEventInfo = useCallback(async () => {
    try {
      const res = await api.get('/settings/public');
      if (res.data) {
        setEventInfo(res.data);
        document.title = `${res.data.event_name} — Event Management`;
      }
    } catch {
      // Keep default branding if backend is momentarily unreachable
    } finally {
      setLoaded(true);
    }
  }, []);

  useEffect(() => {
    refreshEventInfo();
  }, [refreshEventInfo]);

  return (
    <EventContext.Provider value={{ eventInfo, loaded, refreshEventInfo }}>
      {children}
    </EventContext.Provider>
  );
}

export function useEvent() {
  const ctx = useContext(EventContext);
  if (!ctx) throw new Error('useEvent must be used within EventProvider');
  return ctx;
}
