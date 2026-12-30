import React, { useCallback, useEffect, useState } from 'react';
import { Search, Users, RefreshCw } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { OPERATOR_NAV } from './OperatorDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormFields';
import { MethodBadge, PassStatusBadge } from '../../components/common/Badge';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { BRANCH_OPTIONS, PASS_STATUS_OPTIONS } from '../../utils/constants';
import { formatDateTime } from '../../utils/format';

export default function OperatorStudents() {
  const [students, setStudents] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [branch, setBranch] = useState('');
  const [passStatus, setPassStatus] = useState('');
  const [mineOnly, setMineOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/students', {
        params: {
          search: search.trim() || undefined,
          branch: branch || undefined,
          pass_status: passStatus || undefined,
          mine_only: mineOnly,
          page_size: 100,
        },
      });
      setStudents(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch {
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }, [search, branch, passStatus, mineOnly]);

  useEffect(() => {
    const t = setTimeout(loadStudents, 220);
    return () => clearTimeout(t);
  }, [loadStudents]);

  return (
    <AppShell
      navItems={OPERATOR_NAV}
      title="Registered Students"
      subtitle={`${total} matching registration records`}
      headerActions={
        <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadStudents}>
          Refresh
        </Button>
      }
    >
      <div className="space-y-4">
        <Card padding="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
            <Input
              label="Search"
              placeholder="Name, roll number, or pass ID"
              icon={Search}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <Select
              label="Branch"
              options={[{ value: '', label: 'All Branches' }, ...BRANCH_OPTIONS]}
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
            />
            <Select
              label="Pass Status"
              options={PASS_STATUS_OPTIONS}
              value={passStatus}
              onChange={(e) => setPassStatus(e.target.value)}
            />
            <label className="flex items-center gap-2.5 rounded-xl border border-slate-700/70 bg-obsidian-900 px-3.5 py-2.5 cursor-pointer text-sm text-slate-200">
              <input
                type="checkbox"
                checked={mineOnly}
                onChange={(e) => setMineOnly(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600 bg-obsidian-950 text-neon-purple focus:ring-neon-purple"
              />
              Only my registrations
            </label>
          </div>
        </Card>

        <Card padding="p-0" className="overflow-hidden">
          {loading ? (
            <Spinner label="Searching students..." />
          ) : students.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={Users}
                title="No students found"
                description="Try clearing your search filters or register a new student."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Student</th>
                    <th className="px-4 py-3 font-semibold">Roll Number</th>
                    <th className="px-4 py-3 font-semibold">Branch / Year</th>
                    <th className="px-4 py-3 font-semibold">Pass ID</th>
                    <th className="px-4 py-3 font-semibold">Payment</th>
                    <th className="px-4 py-3 font-semibold">Pass Status</th>
                    <th className="px-4 py-3 font-semibold">Entry Method</th>
                    <th className="px-4 py-3 font-semibold">Registered By</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {students.map((st) => (
                    <tr key={st.id} className="hover:bg-slate-800/30">
                      <td className="px-4 py-3">
                        <p className="font-semibold text-white">{st.full_name}</p>
                        {st.email ? (
                          <p className="text-[11px] text-slate-300 truncate max-w-[200px]">{st.email}</p>
                        ) : null}
                        <p className="text-[11px] text-slate-400 font-mono">{st.mobile_number}</p>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300">
                        {st.roll_number}
                      </td>
                      <td className="px-4 py-3">
                        <p className="text-xs text-slate-200">{st.branch}</p>
                        <p className="text-[11px] text-slate-400">{st.academic_year}</p>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-purple-300 whitespace-nowrap">
                        {st.current_pass?.pass_id || '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-200 font-medium whitespace-nowrap">
                        {st.payment_mode || 'Cash'}
                      </td>
                      <td className="px-4 py-3">
                        <PassStatusBadge status={st.current_pass?.status} />
                      </td>
                      <td className="px-4 py-3">
                        {st.current_pass?.check_in_method ? (
                          <MethodBadge method={st.current_pass.check_in_method} />
                        ) : (
                          <span className="text-xs text-slate-500">—</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400">
                        <p className="text-slate-200 font-medium">@{st.created_by_username}</p>
                        <p className="text-[11px]">{formatDateTime(st.created_at)}</p>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
