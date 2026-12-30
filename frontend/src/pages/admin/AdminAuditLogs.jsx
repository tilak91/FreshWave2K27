import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, ScrollText, Trash2 } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { ADMIN_NAV } from './AdminDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Select } from '../../components/common/FormFields';
import { Badge } from '../../components/common/Badge';
import Modal from '../../components/common/Modal';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { extractErrorMessage, formatDateTime } from '../../utils/format';

const ACTION_OPTIONS = [
  { value: '', label: 'All Actions' },
  { value: 'LOGIN_SUCCESS', label: 'Login Success' },
  { value: 'LOGIN_FAILED', label: 'Login Failed' },
  { value: 'STUDENT_REGISTERED', label: 'Student Registered' },
  { value: 'STUDENT_UPDATED', label: 'Student Updated' },
  { value: 'CHECKED_IN_STUDENT_RECORD_DELETED', label: 'Checked-In Record Removed' },
  { value: 'STUDENT_HARD_DELETED', label: 'Student Permanently Deleted' },
  { value: 'HIDDEN_STUDENTS_PURGED', label: 'Hidden Students Purged' },
  { value: 'PASS_EMAIL_SENT', label: 'Pass Email Sent' },
  { value: 'PASS_EMAIL_FAILED', label: 'Pass Email Failed' },
  { value: 'PASS_REVOKED', label: 'Pass Revoked' },
  { value: 'PASS_REPLACED', label: 'Pass Replaced' },
  { value: 'ENTRY_APPROVED_QR', label: 'Entry Approved (QR)' },
  { value: 'ENTRY_APPROVED_MANUAL', label: 'Entry Approved (Manual)' },
  { value: 'ENTRY_LOG_DELETED', label: 'Entry Log Deleted' },
  { value: 'ENTRY_LOGS_CLEARED', label: 'Entry Logs Cleared' },
  { value: 'USER_CREATED', label: 'User Created' },
  { value: 'USER_STATUS_UPDATED', label: 'User Status Updated' },
  { value: 'USER_PASSWORD_RESET', label: 'Password Reset' },
  { value: 'EVENT_SETTINGS_UPDATED', label: 'Event Settings Updated' },
  { value: 'EXPORT_STUDENTS_CSV', label: 'Export Students CSV' },
  { value: 'EXPORT_ENTRY_LOGS_CSV', label: 'Export Entry Logs CSV' },
];

export default function AdminAuditLogs() {
  const toast = useToast();
  const [logs, setLogs] = useState([]);
  const [total, setTotal] = useState(0);
  const [action, setAction] = useState('');
  const [loading, setLoading] = useState(true);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [confirmClearAll, setConfirmClearAll] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const loadAudit = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/audit', {
        params: { action: action || undefined, page_size: 100 },
      });
      setLogs(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch {
      setLogs([]);
    } finally {
      setLoading(false);
    }
  }, [action]);

  useEffect(() => {
    loadAudit();
  }, [loadAudit]);

  const handleDeleteOne = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.delete(`/audit/${deleteTarget.id}`);
      toast.success('Event log deleted.');
      setDeleteTarget(null);
      loadAudit();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to delete event log.'));
    } finally {
      setDeleting(false);
    }
  };

  const handleDeleteAll = async () => {
    setDeleting(true);
    try {
      const res = await api.delete('/audit');
      toast.success(`Cleared ${res.data.deleted_count ?? 0} event log(s).`);
      setConfirmClearAll(false);
      loadAudit();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to clear event logs.'));
    } finally {
      setDeleting(false);
    }
  };

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="System Audit Logs"
      subtitle={`${total} security & operational events`}
      headerActions={
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadAudit}>
            Refresh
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
        <div className="max-w-xs">
          <Select
            label="Filter by Action"
            options={ACTION_OPTIONS}
            value={action}
            onChange={(e) => setAction(e.target.value)}
          />
        </div>

        <Card padding="p-0" className="overflow-hidden">
          {loading ? (
            <Spinner label="Loading audit trail..." />
          ) : logs.length === 0 ? (
            <div className="p-6">
              <EmptyState icon={ScrollText} title="No audit events found" />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-obsidian-900/90 uppercase tracking-wider text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Timestamp</th>
                    <th className="px-4 py-3 font-semibold">Actor</th>
                    <th className="px-4 py-3 font-semibold">Action</th>
                    <th className="px-4 py-3 font-semibold">Entity</th>
                    <th className="px-4 py-3 font-semibold">IP</th>
                    <th className="px-4 py-3 font-semibold">Details</th>
                    <th className="px-4 py-3 font-semibold text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {logs.map((row) => (
                    <tr key={row.id} className="hover:bg-slate-800/30">
                      <td className="px-4 py-3 font-mono text-slate-300 whitespace-nowrap">
                        {formatDateTime(row.created_at)}
                      </td>
                      <td className="px-4 py-3 text-cyan-300 font-medium">
                        @{row.actor_username || 'system'}
                      </td>
                      <td className="px-4 py-3">
                        <Badge
                          tone={
                            row.action.includes('FAILED') || row.action.includes('REVOKED') || row.action.includes('BLOCKED')
                              ? 'red'
                              : row.action.includes('APPROVED') || row.action.includes('SUCCESS')
                              ? 'green'
                              : 'purple'
                          }
                        >
                          {row.action}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-300 whitespace-nowrap">
                        {row.entity_type}
                        {row.entity_id ? `:${row.entity_id}` : ''}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-400 whitespace-nowrap">
                        {row.ip_address || '—'}
                      </td>
                      <td className="px-4 py-3 font-mono text-[11px] text-slate-400 max-w-xs truncate">
                        {JSON.stringify(row.details || {})}
                      </td>
                      <td className="px-4 py-3 text-right">
                        <Button
                          variant="danger"
                          size="sm"
                          icon={Trash2}
                          onClick={() => setDeleteTarget(row)}
                          title="Delete this event log"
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

      {/* Confirm Delete Single Event Log */}
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Delete Event Log"
        subtitle={deleteTarget ? `Log #${deleteTarget.id} · ${deleteTarget.action}` : ''}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            This removes only this audit log entry. Student registrations, passes, and check-in
            statuses will <strong>not</strong> be affected.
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

      {/* Confirm Delete All Event Logs */}
      <Modal
        open={confirmClearAll}
        onClose={() => setConfirmClearAll(false)}
        title="Delete All Event Logs"
        subtitle={`This will permanently delete ${total} event log record(s).`}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            All system audit log entries will be cleared. Student registrations, passes, and
            check-in statuses will remain completely intact.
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
