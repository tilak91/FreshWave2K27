import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Database, RefreshCw, Search, Trash2, AlertTriangle } from 'lucide-react';
import { Card } from '../common/Card';
import Button from '../common/Button';
import { Input, Select } from '../common/FormFields';
import { Badge, PassStatusBadge } from '../common/Badge';
import Modal from '../common/Modal';
import { EmptyState, Spinner } from '../common/Feedback';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { extractErrorMessage, formatDateTime } from '../../utils/format';

const VISIBILITY_OPTIONS = [
  { value: 'all', label: 'All DB Records (Visible + Hidden)' },
  { value: 'visible', label: 'Visible Only' },
  { value: 'hidden', label: 'Hidden / Previously Removed Only' },
];

export default function DatabaseManagementBlock({ onDatabaseChanged }) {
  const toast = useToast();
  const toastRef = useRef(toast);
  toastRef.current = toast;
  const [rows, setRows] = useState([]);
  const [stats, setStats] = useState({ total: 0, visible_count: 0, hidden_count: 0 });
  const [search, setSearch] = useState('');
  const [visibility, setVisibility] = useState('all');
  const [loading, setLoading] = useState(true);

  const [quickRoll, setQuickRoll] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null); // student row
  const [confirmQuickDelete, setConfirmQuickDelete] = useState(false);
  const [confirmPurgeHidden, setConfirmPurgeHidden] = useState(false);
  const [busy, setBusy] = useState(false);

  const loadRecords = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/database/students', {
        params: {
          search: search.trim() || undefined,
          visibility,
          page_size: 150,
        },
      });
      setRows(res.data.items || []);
      setStats({
        total: res.data.total || 0,
        visible_count: res.data.visible_count || 0,
        hidden_count: res.data.hidden_count || 0,
      });
    } catch (err) {
      toastRef.current.error(extractErrorMessage(err, 'Failed to load database records.'));
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, [search, visibility]);

  useEffect(() => {
    const t = setTimeout(loadRecords, 220);
    return () => clearTimeout(t);
  }, [loadRecords]);

  const notifyChanged = async () => {
    await loadRecords();
    if (typeof onDatabaseChanged === 'function') {
      await onDatabaseChanged();
    }
  };

  const handleHardDelete = async () => {
    if (!deleteTarget) return;
    setBusy(true);
    try {
      const res = await api.delete(`/database/students/${deleteTarget.id}`);
      toast.success(
        `Permanently deleted ${res.data.roll_number} from database. This roll number can now be registered again.`
      );
      setDeleteTarget(null);
      await notifyChanged();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to permanently delete student.'));
    } finally {
      setBusy(false);
    }
  };

  const handleQuickDeleteByRoll = async () => {
    const cleaned = quickRoll.trim();
    if (!cleaned) return;
    setBusy(true);
    try {
      const res = await api.delete(
        `/database/students/by-roll/${encodeURIComponent(cleaned)}`
      );
      toast.success(
        `Permanently deleted ${res.data.roll_number} (${res.data.deleted_passes} pass record(s) removed).`
      );
      setQuickRoll('');
      setConfirmQuickDelete(false);
      await notifyChanged();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'No matching roll number found in database.'));
    } finally {
      setBusy(false);
    }
  };

  const handlePurgeHidden = async () => {
    setBusy(true);
    try {
      const res = await api.delete('/database/students/hidden/purge');
      toast.success(
        `Purged ${res.data.deleted_count || 0} hidden/previous student record(s) from database.`
      );
      setConfirmPurgeHidden(false);
      await notifyChanged();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to purge hidden records.'));
    } finally {
      setBusy(false);
    }
  };

  return (
    <Card className="max-w-4xl border-rose-500/30">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 mb-5 border-b border-slate-800">
        <div className="flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-rose-500/15 border border-rose-500/35 flex items-center justify-center text-rose-300">
            <Database className="h-5 w-5" />
          </div>
          <div>
            <h3 className="font-display text-base font-bold text-white">
              Database Handling — Student Records
            </h3>
            <p className="text-xs text-slate-400">
              View &amp; permanently remove existing or hidden records to free up roll numbers for
              re-registration.
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadRecords}>
            Refresh
          </Button>
          <Button
            variant="danger"
            size="sm"
            icon={Trash2}
            disabled={stats.hidden_count === 0}
            onClick={() => setConfirmPurgeHidden(true)}
          >
            Purge Hidden ({stats.hidden_count})
          </Button>
        </div>
      </div>

      {/* Warning Notice */}
      <div className="mb-4 rounded-xl border border-amber-500/35 bg-amber-500/10 p-3.5 flex items-start gap-2.5 text-xs text-amber-100 leading-relaxed">
        <AlertTriangle className="h-4 w-4 text-amber-300 shrink-0 mt-0.5" />
        <p>
          <strong>Permanent Action:</strong> Deleting a student here permanently removes their
          student record and pass(es) from the database so that the roll number can be registered
          again. Historical entry logs are preserved without personal links.
        </p>
      </div>

      {/* Quick Delete by Roll Number */}
      <div className="mb-5 flex flex-col sm:flex-row gap-2.5 items-end">
        <Input
          label="Quick Delete by Roll Number"
          placeholder="Enter roll number"
          value={quickRoll}
          onChange={(e) => setQuickRoll(e.target.value.toUpperCase())}
          autoCapitalize="characters"
        />
        <Button
          variant="danger"
          icon={Trash2}
          disabled={quickRoll.trim().length < 2}
          onClick={() => setConfirmQuickDelete(true)}
          className="sm:shrink-0 w-full sm:w-auto"
        >
          Remove Roll Number
        </Button>
      </div>

      {/* Stats + Filters */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 mb-4">
        <Input
          label="Search Database"
          placeholder="Name, email, roll number, or pass ID"
          icon={Search}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Select
          label="Record Visibility"
          options={VISIBILITY_OPTIONS}
          value={visibility}
          onChange={(e) => setVisibility(e.target.value)}
        />
      </div>

      <p className="text-[11px] text-slate-400 mb-3">
        Showing <strong className="text-slate-200">{rows.length}</strong> of{' '}
        <strong className="text-slate-200">{stats.total}</strong> matching ·{' '}
        <span className="text-emerald-300">{stats.visible_count} visible</span> ·{' '}
        <span className="text-amber-300">{stats.hidden_count} hidden/previous</span>
      </p>

      {/* Records Table */}
      <div className="rounded-xl border border-slate-800 overflow-hidden bg-obsidian-950/50">
        {loading ? (
          <Spinner label="Loading database records..." />
        ) : rows.length === 0 ? (
          <div className="p-6">
            <EmptyState
              icon={Database}
              title="No matching database records"
              description="Try changing your search term or visibility filter."
            />
          </div>
        ) : (
          <div className="overflow-x-auto max-h-96 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-obsidian-900/95 uppercase tracking-wider text-slate-400 border-b border-slate-800 sticky top-0 z-10">
                <tr>
                  <th className="px-3.5 py-2.5 font-semibold">Student</th>
                  <th className="px-3.5 py-2.5 font-semibold">Roll No.</th>
                  <th className="px-3.5 py-2.5 font-semibold">DB State</th>
                  <th className="px-3.5 py-2.5 font-semibold">Pass Status</th>
                  <th className="px-3.5 py-2.5 font-semibold">Registered</th>
                  <th className="px-3.5 py-2.5 font-semibold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {rows.map((st) => (
                  <tr key={st.id} className="hover:bg-slate-800/30">
                    <td className="px-3.5 py-2.5">
                      <p className="font-semibold text-white">{st.full_name}</p>
                      <p className="text-[11px] text-slate-400 truncate max-w-[180px]">
                        {st.email || st.mobile_number}
                      </p>
                    </td>
                    <td className="px-3.5 py-2.5 font-mono text-cyan-300 whitespace-nowrap">
                      {st.roll_number}
                    </td>
                    <td className="px-3.5 py-2.5">
                      <Badge tone={st.is_hidden ? 'amber' : 'green'}>
                        {st.is_hidden ? 'HIDDEN' : 'VISIBLE'}
                      </Badge>
                    </td>
                    <td className="px-3.5 py-2.5">
                      <PassStatusBadge status={st.current_pass?.status} />
                    </td>
                    <td className="px-3.5 py-2.5 text-slate-400 whitespace-nowrap">
                      {formatDateTime(st.created_at)}
                    </td>
                    <td className="px-3.5 py-2.5 text-right">
                      <Button
                        variant="danger"
                        size="sm"
                        icon={Trash2}
                        onClick={() => setDeleteTarget(st)}
                      >
                        Delete from DB
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Confirm Single Hard Delete */}
      <Modal
        open={!!deleteTarget}
        onClose={() => setDeleteTarget(null)}
        title="Permanently Delete Student from Database"
        subtitle={
          deleteTarget ? `${deleteTarget.full_name} (${deleteTarget.roll_number})` : ''
        }
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            This will permanently delete this student and all associated pass(es) from the database.
            The roll number{' '}
            <strong className="font-mono text-cyan-300">{deleteTarget?.roll_number}</strong> will be
            released and can be registered again. This cannot be undone.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDeleteTarget(null)}>
              Cancel
            </Button>
            <Button variant="danger" icon={Trash2} loading={busy} onClick={handleHardDelete}>
              Permanently Delete
            </Button>
          </div>
        </div>
      </Modal>

      {/* Confirm Quick Delete by Roll Number */}
      <Modal
        open={confirmQuickDelete}
        onClose={() => setConfirmQuickDelete(false)}
        title="Remove Roll Number from Database"
        subtitle={`Roll Number: ${quickRoll.trim().toUpperCase()}`}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            This permanently deletes the student matching roll number{' '}
            <strong className="font-mono text-cyan-300">{quickRoll.trim().toUpperCase()}</strong>{' '}
            along with their pass(es), allowing fresh re-registration.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setConfirmQuickDelete(false)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              icon={Trash2}
              loading={busy}
              onClick={handleQuickDeleteByRoll}
            >
              Confirm Permanent Delete
            </Button>
          </div>
        </div>
      </Modal>

      {/* Confirm Purge All Hidden */}
      <Modal
        open={confirmPurgeHidden}
        onClose={() => setConfirmPurgeHidden(false)}
        title="Purge All Hidden Student Records"
        subtitle={`${stats.hidden_count} previously removed record(s) will be permanently deleted.`}
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            All students marked <strong>HIDDEN</strong> (previously deleted from the main table) and
            their passes will be permanently deleted from the database, freeing up their roll
            numbers. Visible active/checked-in students are not affected.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setConfirmPurgeHidden(false)}>
              Cancel
            </Button>
            <Button variant="danger" icon={Trash2} loading={busy} onClick={handlePurgeHidden}>
              Purge Hidden Records
            </Button>
          </div>
        </div>
      </Modal>
    </Card>
  );
}
