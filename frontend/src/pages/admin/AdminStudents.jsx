import React, { useCallback, useEffect, useState } from 'react';
import { Search, Edit3, Ban, RefreshCw, Download, Users, RotateCw, Trash2 } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { ADMIN_NAV } from './AdminDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormFields';
import { MethodBadge, PassStatusBadge } from '../../components/common/Badge';
import Modal from '../../components/common/Modal';
import DigitalPassCard from '../../components/pass/DigitalPassCard';
import { EmptyState, Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import {
  ACADEMIC_YEAR_OPTIONS,
  BRANCH_OPTIONS,
  ENTRY_METHOD_OPTIONS,
  PASS_STATUS_OPTIONS,
  PAYMENT_MODE_OPTIONS,
} from '../../utils/constants';
import { extractErrorMessage, formatDateTime, triggerBlobDownload } from '../../utils/format';

export default function AdminStudents() {
  const toast = useToast();
  const [students, setStudents] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState('');
  const [branch, setBranch] = useState('');
  const [academicYear, setAcademicYear] = useState('');
  const [passStatus, setPassStatus] = useState('');
  const [verificationMethod, setVerificationMethod] = useState('');

  // Modals
  const [editing, setEditing] = useState(null);
  const [editForm, setEditForm] = useState({});
  const [savingEdit, setSavingEdit] = useState(false);

  const [revoking, setRevoking] = useState(null);
  const [revokeReason, setRevokeReason] = useState('');
  const [submittingRevoke, setSubmittingRevoke] = useState(false);

  const [replacing, setReplacing] = useState(null);
  const [replaceReason, setReplaceReason] = useState('Damaged or lost digital pass');
  const [submittingReplace, setSubmittingReplace] = useState(false);

  const [issuedReplacement, setIssuedReplacement] = useState(null);

  const [deletingCheckedIn, setDeletingCheckedIn] = useState(null);
  const [submittingDelete, setSubmittingDelete] = useState(false);

  const loadStudents = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/students', {
        params: {
          search: search.trim() || undefined,
          branch: branch || undefined,
          academic_year: academicYear || undefined,
          pass_status: passStatus || undefined,
          verification_method: verificationMethod || undefined,
          page_size: 150,
        },
      });
      setStudents(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch {
      setStudents([]);
    } finally {
      setLoading(false);
    }
  }, [search, branch, academicYear, passStatus, verificationMethod]);

  useEffect(() => {
    const t = setTimeout(loadStudents, 220);
    return () => clearTimeout(t);
  }, [loadStudents]);

  const openEdit = (st) => {
    setEditing(st);
    setEditForm({
      full_name: st.full_name,
      email: st.email || '',
      roll_number: st.roll_number,
      mobile_number: st.mobile_number,
      branch: st.branch,
      academic_year: st.academic_year,
      payment_mode: st.payment_mode || 'Cash',
    });
  };

  const handleSaveEdit = async (e) => {
    e.preventDefault();
    setSavingEdit(true);
    try {
      const payload = {
        ...editForm,
        email: editForm.email?.trim() ? editForm.email.trim().toLowerCase() : undefined,
      };
      await api.patch(`/students/${editing.id}`, payload);
      toast.success('Student record updated.');
      setEditing(null);
      loadStudents();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to update student.'));
    } finally {
      setSavingEdit(false);
    }
  };

  const handleDeleteCheckedIn = async () => {
    if (!deletingCheckedIn) return;
    setSubmittingDelete(true);
    try {
      await api.delete(`/students/${deletingCheckedIn.id}/checked-in`);
      toast.success(`Removed ${deletingCheckedIn.full_name} from the list. Check-in status remains locked.`);
      setDeletingCheckedIn(null);
      loadStudents();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to remove student record.'));
    } finally {
      setSubmittingDelete(false);
    }
  };

  const handleRevoke = async (e) => {
    e.preventDefault();
    if (!revoking?.current_pass) return;
    setSubmittingRevoke(true);
    try {
      await api.post(`/passes/${revoking.current_pass.id}/revoke`, {
        reason: revokeReason.trim(),
      });
      toast.success(`Pass ${revoking.current_pass.pass_id} revoked.`);
      setRevoking(null);
      setRevokeReason('');
      loadStudents();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to revoke pass.'));
    } finally {
      setSubmittingRevoke(false);
    }
  };

  const handleReplace = async (e) => {
    e.preventDefault();
    if (!replacing?.current_pass) return;
    setSubmittingReplace(true);
    try {
      const res = await api.post(`/passes/${replacing.current_pass.id}/replace`, {
        reason: replaceReason.trim(),
      });
      toast.success(`Replacement pass ${res.data.pass_info.pass_id} issued!`);
      setReplacing(null);
      setIssuedReplacement(res.data);
      loadStudents();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to issue replacement pass.'));
    } finally {
      setSubmittingReplace(false);
    }
  };

  const handleExport = async () => {
    try {
      const res = await api.get('/exports/students', { responseType: 'blob' });
      triggerBlobDownload(new Blob([res.data], { type: 'text/csv;charset=utf-8' }), 'freshwave2026_students.csv');
      toast.success('Student CSV exported.');
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Export failed.'));
    }
  };

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="Students & Pass Management"
      subtitle={`${total} matching student registrations`}
      headerActions={
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadStudents}>
            Refresh
          </Button>
          <Button variant="primary" size="sm" icon={Download} onClick={handleExport}>
            Export CSV
          </Button>
        </div>
      }
    >
      <div className="space-y-4">
        <Card padding="p-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <Input
              label="Search"
              placeholder="Name, roll, pass ID"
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
              label="Academic Year"
              options={[{ value: '', label: 'All Years' }, ...ACADEMIC_YEAR_OPTIONS]}
              value={academicYear}
              onChange={(e) => setAcademicYear(e.target.value)}
            />
            <Select
              label="Pass Status"
              options={PASS_STATUS_OPTIONS}
              value={passStatus}
              onChange={(e) => setPassStatus(e.target.value)}
            />
            <Select
              label="Check-In Method"
              options={ENTRY_METHOD_OPTIONS}
              value={verificationMethod}
              onChange={(e) => setVerificationMethod(e.target.value)}
            />
          </div>
        </Card>

        <Card padding="p-0" className="overflow-hidden">
          {loading ? (
            <Spinner label="Loading students..." />
          ) : students.length === 0 ? (
            <div className="p-6">
              <EmptyState
                icon={Users}
                title="No matching students"
                description="Adjust your search or filters to view student records."
              />
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Student</th>
                    <th className="px-4 py-3 font-semibold">Roll No.</th>
                    <th className="px-4 py-3 font-semibold">Branch / Year</th>
                    <th className="px-4 py-3 font-semibold">Pass</th>
                    <th className="px-4 py-3 font-semibold">Payment</th>
                    <th className="px-4 py-3 font-semibold">Entry Verification</th>
                    <th className="px-4 py-3 font-semibold">Operator</th>
                    <th className="px-4 py-3 font-semibold text-right">Actions</th>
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
                        <p className="text-[11px] font-mono text-slate-400">{st.mobile_number}</p>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-cyan-300 whitespace-nowrap">
                        {st.roll_number}
                      </td>
                      <td className="px-4 py-3">
                        <p className="text-xs text-slate-200">{st.branch}</p>
                        <p className="text-[11px] text-slate-400">{st.academic_year}</p>
                      </td>
                      <td className="px-4 py-3 space-y-1">
                        <p className="font-mono text-xs text-purple-300 whitespace-nowrap">
                          {st.current_pass?.pass_id || '—'}
                        </p>
                        <PassStatusBadge status={st.current_pass?.status} />
                      </td>
                      <td className="px-4 py-3 text-xs font-medium text-slate-200 whitespace-nowrap">
                        {st.payment_mode || 'Cash'}
                      </td>
                      <td className="px-4 py-3 text-xs">
                        {st.current_pass?.status === 'USED' ? (
                          <div className="space-y-1">
                            <MethodBadge method={st.current_pass.check_in_method} />
                            <p className="text-[10px] text-slate-400">
                              by @{st.current_pass.checked_in_by_username || 'staff'} ·{' '}
                              {formatDateTime(st.current_pass.checked_in_at)}
                            </p>
                          </div>
                        ) : (
                          <span className="text-slate-500">Not checked in</span>
                        )}
                      </td>
                      <td className="px-4 py-3 text-xs text-slate-300 whitespace-nowrap">
                        @{st.created_by_username}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex items-center justify-end gap-1.5">
                          <Button
                            variant="ghost"
                            size="sm"
                            icon={Edit3}
                            onClick={() => openEdit(st)}
                            title="Edit student"
                          >
                            Edit
                          </Button>
                          {st.current_pass && st.current_pass.status !== 'USED' ? (
                            <Button
                              variant="secondary"
                              size="sm"
                              icon={RotateCw}
                              onClick={() => {
                                setReplacing(st);
                                setReplaceReason('Replacement pass authorized by admin');
                              }}
                              title="Issue replacement pass"
                            >
                              Replace
                            </Button>
                          ) : null}
                          {st.current_pass && st.current_pass.status === 'ACTIVE' ? (
                            <Button
                              variant="danger"
                              size="sm"
                              icon={Ban}
                              onClick={() => {
                                setRevoking(st);
                                setRevokeReason('');
                              }}
                              title="Revoke pass"
                            >
                              Revoke
                            </Button>
                          ) : null}
                          {st.current_pass && st.current_pass.status === 'USED' ? (
                            <Button
                              variant="danger"
                              size="sm"
                              icon={Trash2}
                              onClick={() => setDeletingCheckedIn(st)}
                              title="Delete checked-in student record"
                            >
                              Delete Record
                            </Button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* Edit Student Modal */}
      <Modal
        open={!!editing}
        onClose={() => setEditing(null)}
        title="Edit Student Details"
        subtitle={editing ? `UID: ${editing.student_uid}` : ''}
      >
        <form onSubmit={handleSaveEdit} className="space-y-4">
          <Input
            label="Full Name"
            value={editForm.full_name || ''}
            onChange={(e) => setEditForm({ ...editForm, full_name: e.target.value })}
          />
          <Input
            label="Student Email"
            type="email"
            value={editForm.email || ''}
            onChange={(e) => setEditForm({ ...editForm, email: e.target.value })}
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input
              label="Roll Number"
              value={editForm.roll_number || ''}
              onChange={(e) =>
                setEditForm({ ...editForm, roll_number: e.target.value.toUpperCase() })
              }
            />
            <Input
              label="Mobile Number"
              value={editForm.mobile_number || ''}
              onChange={(e) => setEditForm({ ...editForm, mobile_number: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Select
              label="Branch"
              options={BRANCH_OPTIONS}
              value={editForm.branch || ''}
              onChange={(e) => setEditForm({ ...editForm, branch: e.target.value })}
            />
            <Select
              label="Academic Year"
              options={ACADEMIC_YEAR_OPTIONS}
              value={editForm.academic_year || ''}
              onChange={(e) => setEditForm({ ...editForm, academic_year: e.target.value })}
            />
            <Select
              label="Payment Mode"
              options={PAYMENT_MODE_OPTIONS}
              value={editForm.payment_mode || 'Cash'}
              onChange={(e) => setEditForm({ ...editForm, payment_mode: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setEditing(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={savingEdit}>
              Save Changes
            </Button>
          </div>
        </form>
      </Modal>

      {/* Revoke Pass Modal */}
      <Modal
        open={!!revoking}
        onClose={() => setRevoking(null)}
        title="Revoke Entry Pass"
        subtitle={revoking ? `${revoking.full_name} — ${revoking.current_pass?.pass_id}` : ''}
        size="sm"
      >
        <form onSubmit={handleRevoke} className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            Revoking this pass immediately blocks both QR scanning and manual roll number entry.
            Audit history is preserved.
          </p>
          <Input
            label="Revocation Reason"
            placeholder="e.g. Duplicate or lost pass reported"
            value={revokeReason}
            onChange={(e) => setRevokeReason(e.target.value)}
            required
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setRevoking(null)}>
              Cancel
            </Button>
            <Button
              type="submit"
              variant="danger"
              loading={submittingRevoke}
              disabled={revokeReason.trim().length < 3}
            >
              Confirm Revoke
            </Button>
          </div>
        </form>
      </Modal>

      {/* Replace Pass Modal */}
      <Modal
        open={!!replacing}
        onClose={() => setReplacing(null)}
        title="Issue Replacement Pass"
        subtitle={replacing ? `${replacing.full_name} (${replacing.roll_number})` : ''}
        size="sm"
      >
        <form onSubmit={handleReplace} className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            The existing active pass will be revoked automatically and a brand new cryptographically
            signed QR pass will be issued.
          </p>
          <Input
            label="Reason for Replacement"
            value={replaceReason}
            onChange={(e) => setReplaceReason(e.target.value)}
            required
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setReplacing(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={submittingReplace}>
              Issue New Pass
            </Button>
          </div>
        </form>
      </Modal>

      {/* Newly Issued Replacement Pass Modal */}
      <Modal
        open={!!issuedReplacement}
        onClose={() => setIssuedReplacement(null)}
        title="Replacement Pass Issued"
        subtitle="Download or print immediately — raw QR token is never stored."
        size="md"
      >
        {issuedReplacement ? (
          <DigitalPassCard
            student={issuedReplacement.student}
            passInfo={issuedReplacement.pass_info}
            showActions
          />
        ) : null}
      </Modal>

      {/* Delete Checked-in Student Record Confirmation Modal */}
      <Modal
        open={!!deletingCheckedIn}
        onClose={() => setDeletingCheckedIn(null)}
        title="Delete Checked-In Student Record"
        subtitle={
          deletingCheckedIn
            ? `${deletingCheckedIn.full_name} (${deletingCheckedIn.roll_number})`
            : ''
        }
        size="sm"
      >
        <div className="space-y-4">
          <p className="text-xs text-slate-300 leading-relaxed">
            This removes the student row from the admin/operator display list. Their pass remains{' '}
            <strong className="text-emerald-300">USED (checked in)</strong> and their roll number
            remains locked so the pass can <strong>never</strong> be reused or re-registered.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setDeletingCheckedIn(null)}>
              Cancel
            </Button>
            <Button
              variant="danger"
              icon={Trash2}
              loading={submittingDelete}
              onClick={handleDeleteCheckedIn}
            >
              Confirm Delete Record
            </Button>
          </div>
        </div>
      </Modal>
    </AppShell>
  );
}
