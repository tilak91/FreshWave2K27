import React, { useCallback, useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Users,
  ScanLine,
  UserCog,
  Settings,
  ScrollText,
  RefreshCw,
  CheckCircle2,
  Clock,
  ShieldAlert,
  QrCode,
  UserCheck,
  Download,
  Ticket,
} from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { Card, StatCard } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { MethodBadge, PassStatusBadge, ResultBadge } from '../../components/common/Badge';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { extractErrorMessage, formatShortTime, triggerBlobDownload } from '../../utils/format';

export const ADMIN_NAV = [
  { to: '/admin', label: 'Live Dashboard', icon: LayoutDashboard, end: true },
  { to: '/admin/students', label: 'Students & Passes', icon: Users },
  { to: '/admin/entries', label: 'Entry Logs', icon: ScanLine },
  { to: '/admin/staff', label: 'Staff Accounts', icon: UserCog },
  { to: '/admin/settings', label: 'Event Settings', icon: Settings },
  { to: '/admin/audit', label: 'Audit Logs', icon: ScrollText },
];

export default function AdminDashboard() {
  const toast = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [exporting, setExporting] = useState('');

  const loadAnalytics = useCallback(async () => {
    try {
      const res = await api.get('/analytics/dashboard');
      setData(res.data);
    } catch {
      // handled silently on poll
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(loadAnalytics, 10000);
    return () => clearInterval(id);
  }, [autoRefresh, loadAnalytics]);

  const handleExport = async (type) => {
    setExporting(type);
    try {
      const endpoint = type === 'students' ? '/exports/students' : '/exports/entry-logs';
      const res = await api.get(endpoint, { responseType: 'blob' });
      const filename =
        type === 'students' ? 'freshwave2026_students.csv' : 'freshwave2026_entry_logs.csv';
      triggerBlobDownload(new Blob([res.data], { type: 'text/csv;charset=utf-8' }), filename);
      toast.success(`Exported ${type} CSV.`);
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Export failed.'));
    } finally {
      setExporting('');
    }
  };

  const capacityPct =
    data && data.registration_capacity > 0
      ? Math.min(100, Math.round((data.total_registrations / data.registration_capacity) * 100))
      : 0;

  const checkInPct =
    data && data.total_registrations > 0
      ? Math.min(100, Math.round((data.total_checked_in / data.total_registrations) * 100))
      : 0;

  const qrPct =
    data && data.total_checked_in > 0
      ? Math.round((data.qr_check_ins / data.total_checked_in) * 100)
      : 0;

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="Admin Command Center"
      subtitle="Real-time registration, capacity, QR vs manual entry monitoring"
      headerActions={
        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => setAutoRefresh((v) => !v)}
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold transition-colors ${
              autoRefresh
                ? 'border-emerald-500/40 bg-emerald-500/15 text-emerald-300'
                : 'border-slate-700 bg-obsidian-900 text-slate-400'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                autoRefresh ? 'bg-emerald-400 animate-pulse' : 'bg-slate-500'
              }`}
            />
            {autoRefresh ? 'Live (10s)' : 'Paused'}
          </button>
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadAnalytics}>
            Refresh
          </Button>
          <Button
            variant="secondary"
            size="sm"
            icon={Download}
            loading={exporting === 'students'}
            onClick={() => handleExport('students')}
          >
            Students CSV
          </Button>
          <Button
            variant="secondary"
            size="sm"
            icon={Download}
            loading={exporting === 'entries'}
            onClick={() => handleExport('entries')}
          >
            Entries CSV
          </Button>
        </div>
      }
    >
      {loading ? (
        <Spinner label="Loading live event metrics..." />
      ) : (
        <div className="space-y-6">
          {/* Top KPI Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <StatCard
              label="Total Registered"
              value={data?.total_registrations ?? 0}
              sublabel={`${data?.available_slots ?? 0} slots left of ${data?.registration_capacity ?? 0}`}
              icon={Users}
              accent="purple"
            />
            <StatCard
              label="Checked In"
              value={data?.total_checked_in ?? 0}
              sublabel={`${checkInPct}% attendance rate`}
              icon={CheckCircle2}
              accent="emerald"
            />
            <StatCard
              label="Pending Entries"
              value={data?.pending_entries ?? 0}
              sublabel={`${data?.active_passes ?? 0} active passes ready`}
              icon={Clock}
              accent="cyan"
            />
            <StatCard
              label="Revoked Passes"
              value={data?.revoked_passes ?? 0}
              sublabel={`${data?.failed_attempts ?? 0} denied scan attempts`}
              icon={ShieldAlert}
              accent="rose"
            />
          </div>

          {/* Capacity & Verification Method Breakdown */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-display text-base font-bold text-white">
                    Registration Capacity
                  </h3>
                  <p className="text-xs text-slate-400">
                    Status:{' '}
                    <span
                      className={
                        data?.registration_enabled ? 'text-emerald-300 font-semibold' : 'text-rose-300 font-semibold'
                      }
                    >
                      {data?.registration_enabled ? 'OPEN' : 'PAUSED'}
                    </span>
                  </p>
                </div>
                <span className="font-mono text-sm font-bold text-cyan-300">
                  {data?.total_registrations ?? 0} / {data?.registration_capacity ?? 0} ({capacityPct}%)
                </span>
              </div>
              <div className="h-3.5 w-full rounded-full bg-obsidian-950 border border-slate-800 overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-neon-purple via-indigo-500 to-neon-cyan transition-all duration-500"
                  style={{ width: `${capacityPct}%` }}
                />
              </div>

              {/* Branch Breakdown */}
              <div className="mt-5">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-3">
                  Registrations by Branch
                </p>
                {!data?.branch_breakdown?.length ? (
                  <p className="text-xs text-slate-500">No registrations recorded yet.</p>
                ) : (
                  <div className="space-y-2.5 max-h-48 overflow-y-auto pr-1">
                    {data.branch_breakdown.map((b) => {
                      const pct =
                        b.registered > 0 ? Math.round((b.checked_in / b.registered) * 100) : 0;
                      return (
                        <div key={b.branch} className="space-y-1">
                          <div className="flex justify-between text-xs gap-2">
                            <span className="text-slate-200 truncate">{b.branch}</span>
                            <span className="font-mono text-slate-400 shrink-0">
                              {b.checked_in}/{b.registered} in
                            </span>
                          </div>
                          <div className="h-1.5 rounded-full bg-obsidian-950 overflow-hidden">
                            <div
                              className="h-full rounded-full bg-gradient-to-r from-neon-blue to-emerald-400"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </Card>

            <Card>
              <h3 className="font-display text-base font-bold text-white mb-1">
                Entry Verification Methods
              </h3>
              <p className="text-xs text-slate-400 mb-5">
                Real-time breakdown of QR Code vs Manual Roll Number check-ins
              </p>
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-2xl border border-sky-500/30 bg-sky-500/10 p-4">
                  <div className="flex items-center gap-2 text-sky-300 text-xs font-bold uppercase tracking-wider">
                    <QrCode className="h-4 w-4" />
                    QR Check-Ins
                  </div>
                  <p className="mt-2 font-display text-3xl font-bold text-white tabular-nums">
                    {data?.qr_check_ins ?? 0}
                  </p>
                  <p className="text-[11px] text-sky-200/80 mt-0.5">{qrPct}% of total entries</p>
                </div>
                <div className="rounded-2xl border border-purple-500/30 bg-purple-500/10 p-4">
                  <div className="flex items-center gap-2 text-purple-300 text-xs font-bold uppercase tracking-wider">
                    <UserCheck className="h-4 w-4" />
                    Manual Check-Ins
                  </div>
                  <p className="mt-2 font-display text-3xl font-bold text-white tabular-nums">
                    {data?.manual_check_ins ?? 0}
                  </p>
                  <p className="text-[11px] text-purple-200/80 mt-0.5">
                    {data?.total_checked_in > 0 ? 100 - qrPct : 0}% of total entries
                  </p>
                </div>
              </div>

              <div className="mt-5 h-3 w-full rounded-full bg-obsidian-950 border border-slate-800 overflow-hidden flex">
                <div
                  className="h-full bg-sky-500 transition-all duration-500"
                  style={{ width: `${data?.total_checked_in > 0 ? qrPct : 0}%` }}
                />
                <div
                  className="h-full bg-neon-purple transition-all duration-500"
                  style={{ width: `${data?.total_checked_in > 0 ? 100 - qrPct : 0}%` }}
                />
              </div>

              <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
                <span className="inline-flex items-center gap-1.5">
                  <Ticket className="h-3.5 w-3.5 text-cyan-400" />
                  Last refreshed: {formatShortTime(data?.generated_at)}
                </span>
                <span>One-time entry enforced</span>
              </div>
            </Card>
          </div>

          {/* Recent Activity Tables */}
          <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
            {/* Recent Entry Activity */}
            <Card padding="p-0" className="overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-800">
                <h3 className="font-display text-base font-bold text-white">Recent Entry Activity</h3>
              </div>
              {!data?.recent_entries?.length ? (
                <div className="p-6">
                  <EmptyState
                    icon={ScanLine}
                    title="No entry attempts yet"
                    description="Live gate QR scans and manual roll verifications will appear here."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-obsidian-900/80 uppercase tracking-wider text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="px-4 py-2.5">Student / Roll</th>
                        <th className="px-4 py-2.5">Method</th>
                        <th className="px-4 py-2.5">Result</th>
                        <th className="px-4 py-2.5">Staff</th>
                        <th className="px-4 py-2.5">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {data.recent_entries.map((entry) => (
                        <tr key={entry.id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-2.5">
                            <p className="font-semibold text-white">
                              {entry.student_name || entry.queried_roll_number || 'Unknown QR'}
                            </p>
                            {entry.roll_number ? (
                              <p className="font-mono text-[10px] text-cyan-300">
                                {entry.roll_number}
                              </p>
                            ) : null}
                          </td>
                          <td className="px-4 py-2.5">
                            <MethodBadge method={entry.verification_method} />
                          </td>
                          <td className="px-4 py-2.5">
                            <ResultBadge result={entry.result} />
                          </td>
                          <td className="px-4 py-2.5 text-slate-300">@{entry.gate_staff_username}</td>
                          <td className="px-4 py-2.5 font-mono text-slate-400 whitespace-nowrap">
                            {formatShortTime(entry.scan_time)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>

            {/* Recent Registrations */}
            <Card padding="p-0" className="overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-800">
                <h3 className="font-display text-base font-bold text-white">Recent Registrations</h3>
              </div>
              {!data?.recent_registrations?.length ? (
                <div className="p-6">
                  <EmptyState
                    icon={Users}
                    title="No registrations yet"
                    description="Students registered by operators will show up in real time."
                  />
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-obsidian-900/80 uppercase tracking-wider text-slate-400 border-b border-slate-800">
                      <tr>
                        <th className="px-4 py-2.5">Student</th>
                        <th className="px-4 py-2.5">Roll No.</th>
                        <th className="px-4 py-2.5">Status</th>
                        <th className="px-4 py-2.5">Operator</th>
                        <th className="px-4 py-2.5">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/70">
                      {data.recent_registrations.map((reg) => (
                        <tr key={reg.id} className="hover:bg-slate-800/30">
                          <td className="px-4 py-2.5">
                            <p className="font-semibold text-white">{reg.full_name}</p>
                            <p className="text-[10px] text-slate-400 truncate max-w-[160px]">
                              {reg.branch}
                            </p>
                          </td>
                          <td className="px-4 py-2.5 font-mono text-cyan-300">{reg.roll_number}</td>
                          <td className="px-4 py-2.5">
                            <PassStatusBadge status={reg.pass_status} />
                          </td>
                          <td className="px-4 py-2.5 text-slate-300">@{reg.registered_by}</td>
                          <td className="px-4 py-2.5 font-mono text-slate-400 whitespace-nowrap">
                            {formatShortTime(reg.created_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
