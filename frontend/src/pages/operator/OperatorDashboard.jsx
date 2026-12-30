import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { LayoutDashboard, UserPlus, Users, Ticket, ArrowRight, RefreshCw } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { Card, StatCard } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { PassStatusBadge } from '../../components/common/Badge';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { formatDateTime } from '../../utils/format';

export const OPERATOR_NAV = [
  { to: '/operator', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/operator/register', label: 'Register Student', icon: UserPlus },
  { to: '/operator/students', label: 'Registered Students', icon: Users },
];

export default function OperatorDashboard() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadStats = useCallback(async () => {
    try {
      const res = await api.get('/analytics/operator');
      setStats(res.data);
    } catch {
      // handled cleanly
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadStats();
  }, [loadStats]);

  const pct =
    stats && stats.registration_capacity > 0
      ? Math.min(100, Math.round((stats.total_registrations / stats.registration_capacity) * 100))
      : 0;

  return (
    <AppShell
      navItems={OPERATOR_NAV}
      title="Registration Operator Desk"
      subtitle="Register students, check duplicates, and issue instant digital entry passes"
      headerActions={
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadStats}>
            Refresh
          </Button>
          <Link to="/operator/register">
            <Button variant="primary" size="sm" icon={UserPlus}>
              New Registration
            </Button>
          </Link>
        </div>
      }
    >
      {loading ? (
        <Spinner label="Loading operator dashboard..." />
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              label="My Registrations"
              value={stats?.my_registrations ?? 0}
              sublabel="Registered by your account"
              icon={UserPlus}
              accent="purple"
            />
            <StatCard
              label="Total Registered"
              value={stats?.total_registrations ?? 0}
              sublabel={`of ${stats?.registration_capacity ?? 0} capacity`}
              icon={Users}
              accent="blue"
            />
            <StatCard
              label="Available Slots"
              value={stats?.available_slots ?? 0}
              sublabel={stats?.registration_enabled ? 'Registration OPEN' : 'Registration CLOSED'}
              icon={Ticket}
              accent={stats?.registration_enabled && stats?.available_slots > 0 ? 'emerald' : 'rose'}
            />
            <StatCard
              label="Capacity Used"
              value={`${pct}%`}
              sublabel={stats?.available_slots === 0 ? 'Event is full' : 'Slots remaining'}
              icon={LayoutDashboard}
              accent="cyan"
            />
          </div>

          {/* Capacity progress */}
          <Card>
            <div className="flex items-center justify-between text-xs mb-2">
              <span className="font-semibold uppercase tracking-wider text-slate-300">
                Overall Registration Capacity
              </span>
              <span className="font-mono text-cyan-300 font-semibold">
                {stats?.total_registrations ?? 0} / {stats?.registration_capacity ?? 0}
              </span>
            </div>
            <div className="h-3 w-full rounded-full bg-obsidian-950 border border-slate-800 overflow-hidden">
              <div
                className={`h-full rounded-full transition-all duration-500 ${
                  pct >= 95
                    ? 'bg-gradient-to-r from-rose-500 to-orange-400'
                    : 'bg-gradient-to-r from-neon-purple via-indigo-500 to-neon-cyan'
                }`}
                style={{ width: `${pct}%` }}
              />
            </div>
          </Card>

          {/* Recent Registrations by this Operator */}
          <Card padding="p-0" className="overflow-hidden">
            <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
              <h3 className="font-display text-base font-bold text-white">
                Your Recent Registrations
              </h3>
              <Link
                to="/operator/students"
                className="inline-flex items-center gap-1 text-xs font-semibold text-purple-300 hover:text-purple-200"
              >
                View All <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            {!stats?.recent_registrations?.length ? (
              <div className="p-6">
                <EmptyState
                  icon={UserPlus}
                  title="No students registered by you yet"
                  description="Start registering freshers to generate unique QR entry passes."
                  action={
                    <Link to="/operator/register">
                      <Button variant="primary" icon={UserPlus}>
                        Register First Student
                      </Button>
                    </Link>
                  }
                />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                    <tr>
                      <th className="px-5 py-3 font-semibold">Student</th>
                      <th className="px-5 py-3 font-semibold">Roll Number</th>
                      <th className="px-5 py-3 font-semibold">Branch</th>
                      <th className="px-5 py-3 font-semibold">Pass ID</th>
                      <th className="px-5 py-3 font-semibold">Status</th>
                      <th className="px-5 py-3 font-semibold">Time</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {stats.recent_registrations.map((row) => (
                      <tr key={row.id} className="hover:bg-slate-800/30">
                        <td className="px-5 py-3 font-semibold text-white">{row.full_name}</td>
                        <td className="px-5 py-3 font-mono text-xs text-cyan-300">{row.roll_number}</td>
                        <td className="px-5 py-3 text-xs text-slate-300">{row.branch}</td>
                        <td className="px-5 py-3 font-mono text-xs text-purple-300">
                          {row.pass_id || '—'}
                        </td>
                        <td className="px-5 py-3">
                          <PassStatusBadge status={row.pass_status} />
                        </td>
                        <td className="px-5 py-3 text-xs text-slate-400 whitespace-nowrap">
                          {formatDateTime(row.created_at)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>
      )}
    </AppShell>
  );
}
