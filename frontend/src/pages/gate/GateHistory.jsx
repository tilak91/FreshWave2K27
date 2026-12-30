import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, History } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { GATE_NAV } from './GateDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Select } from '../../components/common/FormFields';
import { MethodBadge, ResultBadge } from '../../components/common/Badge';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { ENTRY_METHOD_OPTIONS } from '../../utils/constants';
import { formatDateTime } from '../../utils/format';

export default function GateHistory() {
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [method, setMethod] = useState('');
  const [loading, setLoading] = useState(true);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/entry/logs', {
        params: { verification_method: method || undefined, page_size: 60 },
      });
      setLogs(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch {
      setLogs([]);
    } finally {
      setLoading(false);
    }
  }, [method]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  return (
    <AppShell
      navItems={GATE_NAV}
      title="My Verification History"
      subtitle={`${total} scan & manual verification attempts recorded under your account`}
      headerActions={
        <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadHistory}>
          Refresh
        </Button>
      }
    >
      <div className="space-y-4">
        <div className="max-w-xs">
          <Select
            label="Filter by Method"
            options={ENTRY_METHOD_OPTIONS}
            value={method}
            onChange={(e) => setMethod(e.target.value)}
          />
        </div>

        <Card padding="p-0" className="overflow-hidden">
          {loading ? (
            <Spinner label="Loading verification history..." />
          ) : logs.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={History}
                title="No verification attempts yet"
                description="QR scans and manual roll number verifications you perform will appear here."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Time</th>
                    <th className="px-4 py-3 font-semibold">Method</th>
                    <th className="px-4 py-3 font-semibold">Result</th>
                    <th className="px-4 py-3 font-semibold">Student / Roll</th>
                    <th className="px-4 py-3 font-semibold">Pass ID</th>
                    <th className="px-4 py-3 font-semibold">Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {logs.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-800/30 transition-colors">
                      <td className="px-4 py-3 font-mono text-xs text-slate-300 whitespace-nowrap">
                        {formatDateTime(log.scan_time)}
                      </td>
                      <td className="px-4 py-3">
                        <MethodBadge method={log.verification_method} />
                      </td>
                      <td className="px-4 py-3">
                        <ResultBadge result={log.result} />
                      </td>
                      <td className="px-4 py-3">
                        {log.student_name ? (
                          <div>
                            <p className="font-semibold text-white text-xs sm:text-sm">
                              {log.student_name}
                            </p>
                            <p className="font-mono text-[11px] text-cyan-300">{log.roll_number}</p>
                          </div>
                        ) : (
                          <span className="font-mono text-xs text-slate-400">
                            {log.queried_roll_number || '—'}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-purple-300 whitespace-nowrap">
                        {log.pass_id || '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400 max-w-[220px] truncate">
                        {log.result === 'APPROVED' && log.id_card_confirmed
                          ? 'Physical College ID verified'
                          : log.rejection_reason || '—'}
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
