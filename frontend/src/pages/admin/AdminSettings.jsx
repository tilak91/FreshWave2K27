import React, { useEffect, useState } from 'react';
import { Save, Settings } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { ADMIN_NAV } from './AdminDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input } from '../../components/common/FormFields';
import { Spinner } from '../../components/common/Feedback';
import DatabaseManagementBlock from '../../components/admin/DatabaseManagementBlock';
import api from '../../api/client';
import { useEvent } from '../../context/EventContext';
import { useToast } from '../../context/ToastContext';
import { extractErrorMessage } from '../../utils/format';

export default function AdminSettings() {
  const { refreshEventInfo } = useEvent();
  const toast = useToast();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [meta, setMeta] = useState({ current_registrations: 0, available_slots: 0 });
  const [form, setForm] = useState({
    event_name: '',
    tagline: '',
    event_date: '',
    college_name: '',
    venue: '',
    pass_category: '',
    registration_capacity: 500,
    registration_enabled: true,
    branding_settings: {
      primary_color: '#A855F7',
      secondary_color: '#3B82F6',
      accent_color: '#06B6D4',
      logo_url: '',
      pass_footer: 'Valid physical College ID card mandatory for entry. Non-transferable.',
    },
  });

  useEffect(() => {
    api
      .get('/settings')
      .then((res) => {
        const d = res.data;
        setMeta({
          current_registrations: d.current_registrations,
          available_slots: d.available_slots,
        });
        setForm({
          event_name: d.event_name,
          tagline: d.tagline,
          event_date: d.event_date,
          college_name: d.college_name,
          venue: d.venue,
          pass_category: d.pass_category,
          registration_capacity: d.registration_capacity,
          registration_enabled: d.registration_enabled,
          branding_settings: {
            primary_color: d.branding_settings?.primary_color || '#A855F7',
            secondary_color: d.branding_settings?.secondary_color || '#3B82F6',
            accent_color: d.branding_settings?.accent_color || '#06B6D4',
            logo_url: d.branding_settings?.logo_url || '',
            pass_footer:
              d.branding_settings?.pass_footer ||
              'Valid physical College ID card mandatory for entry. Non-transferable.',
          },
        });
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      const res = await api.put('/settings', {
        ...form,
        registration_capacity: Number(form.registration_capacity),
      });
      setMeta({
        current_registrations: res.data.current_registrations,
        available_slots: res.data.available_slots,
      });
      await refreshEventInfo();
      toast.success('Event settings saved. Newly generated passes will use the updated branding.');
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to save event settings.'));
    } finally {
      setSaving(false);
    }
  };

  const refreshCapacityMeta = async () => {
    try {
      const res = await api.get('/settings');
      setMeta({
        current_registrations: res.data.current_registrations,
        available_slots: res.data.available_slots,
      });
    } catch {
      // ignore
    }
  };

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="Event Settings & Capacity"
      subtitle="Configure branding, venue, pass details, and registration capacity"
    >
      {loading ? (
        <Spinner label="Loading event settings..." />
      ) : (
        <div className="space-y-8">
          <form onSubmit={handleSave} className="space-y-6 max-w-4xl">
          <Card>
            <div className="flex items-center gap-3 pb-4 mb-5 border-b border-slate-800">
              <div className="h-10 w-10 rounded-xl bg-purple-500/15 border border-purple-500/35 flex items-center justify-center text-purple-300">
                <Settings className="h-5 w-5" />
              </div>
              <div>
                <h3 className="font-display text-base font-bold text-white">Event Branding</h3>
                <p className="text-xs text-slate-400">
                  Displayed across dashboards and newly generated PDF passes
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Input
                label="Event Name"
                value={form.event_name}
                onChange={(e) => setForm({ ...form, event_name: e.target.value })}
                required
              />
              <Input
                label="Tagline"
                value={form.tagline}
                onChange={(e) => setForm({ ...form, tagline: e.target.value })}
                required
              />
              <Input
                label="College Name"
                value={form.college_name}
                onChange={(e) => setForm({ ...form, college_name: e.target.value })}
                required
              />
              <Input
                label="Event Date & Time"
                value={form.event_date}
                onChange={(e) => setForm({ ...form, event_date: e.target.value })}
                required
              />
              <Input
                label="Venue"
                value={form.venue}
                onChange={(e) => setForm({ ...form, venue: e.target.value })}
                required
              />
              <Input
                label="Default Pass Category"
                value={form.pass_category}
                onChange={(e) => setForm({ ...form, pass_category: e.target.value })}
                required
              />
              <Input
                label="Logo URL (optional)"
                placeholder="https://example.com/logo.png"
                value={form.branding_settings.logo_url}
                onChange={(e) =>
                  setForm({
                    ...form,
                    branding_settings: { ...form.branding_settings, logo_url: e.target.value },
                  })
                }
                className="sm:col-span-2"
              />
              <Input
                label="Pass Footer Mandate"
                value={form.branding_settings.pass_footer}
                onChange={(e) =>
                  setForm({
                    ...form,
                    branding_settings: { ...form.branding_settings, pass_footer: e.target.value },
                  })
                }
                className="sm:col-span-2"
              />
            </div>

            <div className="grid grid-cols-3 gap-4 mt-4">
              {['primary_color', 'secondary_color', 'accent_color'].map((key) => (
                <div key={key}>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-1.5">
                    {key.replace('_', ' ')}
                  </label>
                  <div className="flex items-center gap-2 rounded-xl bg-obsidian-900 border border-slate-700/70 px-2.5 py-1.5">
                    <input
                      type="color"
                      value={form.branding_settings[key]}
                      onChange={(e) =>
                        setForm({
                          ...form,
                          branding_settings: { ...form.branding_settings, [key]: e.target.value },
                        })
                      }
                      className="h-7 w-9 rounded bg-transparent border-0 cursor-pointer"
                    />
                    <span className="font-mono text-xs text-slate-300">
                      {form.branding_settings[key]}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h3 className="font-display text-base font-bold text-white mb-1">
              Registration Capacity Control
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Enforced transactionally on the backend to prevent over-registration under concurrent load.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end">
              <Input
                label="Maximum Registrations"
                type="number"
                min={0}
                max={100000}
                value={form.registration_capacity}
                onChange={(e) => setForm({ ...form, registration_capacity: e.target.value })}
              />
              <div className="rounded-xl border border-slate-700/60 bg-obsidian-900 px-4 py-2.5">
                <p className="text-[10px] uppercase tracking-wider text-slate-400">Registered / Open</p>
                <p className="font-mono text-sm font-bold text-cyan-300">
                  {meta.current_registrations} registered · {meta.available_slots} free
                </p>
              </div>
              <label className="flex items-center gap-3 rounded-xl border border-slate-700/70 bg-obsidian-900 px-4 py-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={form.registration_enabled}
                  onChange={(e) => setForm({ ...form, registration_enabled: e.target.checked })}
                  className="h-4 w-4 rounded border-slate-600 bg-obsidian-950 text-emerald-500 focus:ring-emerald-400"
                />
                <span className="text-sm font-semibold text-white">Registration Enabled</span>
              </label>
            </div>
          </Card>

          <div className="flex justify-end">
            <Button type="submit" size="lg" icon={Save} loading={saving}>
              Save Event Settings
            </Button>
          </div>
          </form>

          <DatabaseManagementBlock onDatabaseChanged={refreshCapacityMeta} />
        </div>
      )}
    </AppShell>
  );
}
