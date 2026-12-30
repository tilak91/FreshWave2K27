import React, { useCallback, useEffect, useState } from 'react';
import { Download, RefreshCw, ScanLine, Search, Trash2 } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { ADMIN_NAV } from './AdminDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormFields';
import { MethodBadge, ResultBadge } from '../../components/common/Badge';
import Modal from '../../components/common/Modal';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { ENTRY_METHOD_OPTIONS } from '../../utils/constants';
import { extractErrorMessage, formatDateTime, triggerBlobDownload } from '../../utils/format';

const RESULT_OPTIONS = [
  { value: '', label: 'All Results' },
  { value: 'APPROVED', label: 'Approved' },
  { value: 'ALREADY_CHECKED_IN', label: 'Already Checked In' },
  { value: 'REVOKED', label: 'Revoked' },
  { value: 'INVALID_PASS', label: 'Invalid Pass' },
  { value: 'NOT_FOUND', label: 'Not Found' },
  { value: 'REJECTED', label: 'Rejected' },
];

export default function AdminEntries() {
  const toast = useToast();
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [method, setMethod] = useState('');
  const [result, setResult] = useState('');
  const [loading, setLoading] = useState(true);
  const [deleteTarget, setDeleteTarget] = useState(null); // log object
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/entry/logs', {
        params: {
          search: search.trim() || undefined,
          verification_method: method || undefined,
          result: result || undefined,
          page_size: 150,
        },
      });
      setLogs(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch {
      setLogs([]);
    } finally {
      setLoading(false);
    }
  }, [search, method, result]);

  useEffect(() => {
    const t = setTimeout(loadLogs, 220);
    return () => clearTimeout(t);
  }, [loadLogs]);

  const handleExport = async () => {
    try {
      const res = await api.get('/exports/entry-logs', { responseType: 'blob' });
      triggerBlobDownload(new Blob([res.data], { type: 'text/csv;charset=utf-8' }), 'freshwave2026_entry_logs.csv');
      toast.success('Entry logs CSV exported.');
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Export failed.'));
    }
  };

  const handleDeleteOne = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.delete(`/entry/logs/${deleteTarget.id}`);
      toast.success('Entry log deleted. Student check-in status is unchanged.');
      setDeleteTarget(null);
      loadLogs();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to delete entry log.'));
    } finally {
      setDeleting(false);
    }
  };

  const handleDeleteAll = async () => {
    setDeleting(true);
    try {
      const res = await api.delete('/entry/logs');
      toast.success(`Cleared ${res.data.deleted_count ?? 0} entry log(s). Student passes remain untouched.`);
      setConfirmClearAll(false);
      loadLogs();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to clear entry logs.'));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="Entry Verification Logs"
      subtitle={`${total} QR scan and manual roll-number verification attempts`}
      headerActions={
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadLogs}>
            Refresh
          </Button>
          <Button variant="primary" size="sm" icon={Download} onClick={handleExport}>
            Export CSV
          </Button>
          <Button
            variant="danger"
            size="sm"
            icon={Trash2}
            disabled={total === 0}
            onClick={() => setConfirmClearAll(true)}
          >
            Delete All Logs
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        <Card padding="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Input
              label="Search"
              placeholder="Student name, roll, pass ID"
              icon={Search}
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <Select
              label="Verification Method"
              options={ENTRY_METHOD_OPTIONS}
              value={method}
              onChange={(e) => setMethod(e.target.value)}
            />
            <Select
              label="Result"
              options={RESULT_OPTIONS}
              value={result}
              onChange={(e) => setResult(e.target.value)}
            />
          </div>
        </Card>

        <Card padding="p-0" className="overflow-hidden">
          {loading ? (
            <Spinner label="Loading entry logs..." />
          ) : logs.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={ScanLine}
                title="No entry logs found"
                description="Gate scan and manual verification records will appear here."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Timestamp</th>
                    <th className="px-4 py-3 font-semibold">Verification Method</th>
                    <th className="px-4 py-3 font-semibold">Result</th>
                    <th className="px-4 py-3 font-semibold">Student / Roll</th>
                    <th className="px-4 py-3 font-semibold">Pass ID</th>
                    <th className="px-4 py-3 font-semibold">Gate Staff</th>
                    <th className="px-4 py-3 font-semibold">ID Check / Reason</th>
                    <th className="px-4 py-3 font-semibold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {logs.map((log) => (
                    <tr key={log.id} className="hover:bg-slate-800/30">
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
                            <p className="font-semibold text-white">{log.student_name}</p>
                            <p className="font-mono text-[11px] text-cyan-300">{log.roll_number}</p>
                          </div>
                        ) : (
                          <span className="font-mono text-xs text-slate-400">
                            {log.queried_roll_number || 'Unrecognized QR'}
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-purple-300 whitespace-nowrap">
                        {log.pass_id || '—'}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300">
                        @{log.gate_staff_username}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-400 max-w-[240px]">
                        {log.id_card_confirmed && log.result === 'APPROVED' ? (
                          <span className="text-emerald-300 font-medium">
                            Physical College ID verified
                          </span>
                        ) : (
                          log.rejection_reason || '—'
                        )}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <Button
                          variant="danger"
                          size="sm"
                          icon={Trash2}
                          onClick={() => setDeleteTarget(log)}
                          title="Delete this entry log"
                        >
                          Delete
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* Confirm Delete Single Entry Log */}
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete Entry Log"
        subtitle={deleteTarget ? `Log #${deleteTarget.id} · ${deleteTarget.result}` : ''}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            This permanently deletes only this log entry. Student registrations, passes, and
            check-in statuses will <strong>not</strong> be changed or reset.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button variant="danger" icon={Trash2} loading={deleting} onClick={handleDeleteOne}>
              Confirm Delete
            </Button>
          </div>
        </div>
      </Modal>

      {/* Confirm Delete All Entry Logs */}
      <Modal
        open={confirmClearAll}
        onClose={() => setConfirmClearAll(false)}
        title="Delete All Entry Logs"
        subtitle={`This will permanently delete ${total} entry log record(s).`}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            All entry verification log rows will be removed. Student registrations, passes, and
            one-time check-in statuses will remain completely intact and locked.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setConfirmClearAll(false)}>
              Cancel
            </Button>
            <Button variant="danger" icon={Trash2} loading={deleting} onClick={handleDeleteAll}>
              Delete All Logs
            </Button>
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}
