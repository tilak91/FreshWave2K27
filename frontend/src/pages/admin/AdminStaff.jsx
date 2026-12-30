import React, { useCallback, useEffect, useState } from 'react';
import { UserPlus, KeyRound, Power, ShieldCheck, RefreshCw } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { ADMIN_NAV } from './AdminDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormFields';
import { Badge } from '../../components/common/Badge';
import Modal from '../../components/common/Modal';
import { Spinner } from '../../components/common/Feedback';
import api from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { ROLE_LABELS } from '../../utils/constants';
import { extractErrorMessage, formatDateTime } from '../../utils/format';

const CREATE_ROLE_OPTIONS = [
  { value: 'REGISTRATION_OPERATOR', label: 'Registration Operator' },
  { value: 'GATE_STAFF', label: 'Gate Staff' },
  { value: 'ADMIN', label: 'Administrator' },
];

export default function AdminStaff() {
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState({
    username: '',
    full_name: '',
    role: 'REGISTRATION_OPERATOR',
    password: '',
  });
  const [creating, setCreating] = useState(false);

  const [resetTarget, setResetTarget] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [resetting, setResetting] = useState(false);

  const loadUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await api.get('/users');
      setUsers(res.data || []);
    } catch {
      setUsers([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleCreate = async (e) => {
    e.preventDefault();
    setCreating(true);
    try {
      await api.post('/users', createForm);
      toast.success(`Account @${createForm.username} created.`);
      setShowCreate(false);
      setCreateForm({ username: '', full_name: '', role: 'REGISTRATION_OPERATOR', password: '' });
      loadUsers();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Could not create staff account.'));
    } finally {
      setCreating(false);
    }
  };

  const handleToggleStatus = async (target) => {
    try {
      await api.patch(`/users/${target.id}/status`, { is_active: !target.is_active });
      toast.success(`@${target.username} is now ${target.is_active ? 'deactivated' : 'active'}.`);
      loadUsers();
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Could not update account status.'));
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    setResetting(true);
    try {
      await api.post(`/users/${resetTarget.id}/reset-password`, { new_password: newPassword });
      toast.success(`Password reset for @${resetTarget.username}.`);
      setResetTarget(null);
      setNewPassword('');
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Could not reset password.'));
    } finally {
      setResetting(false);
    }
  };

  const roleTone = (role) =>
    role === 'ADMIN' ? 'purple' : role === 'REGISTRATION_OPERATOR' ? 'cyan' : 'blue';

  return (
    <AppShell
      navItems={ADMIN_NAV}
      title="Staff Account Management"
      subtitle="Create & manage Administrator, Registration Operator, and Gate Staff accounts"
      headerActions={
        <div className="flex gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadUsers}>
            Refresh
          </Button>
          <Button variant="primary" size="sm" icon={UserPlus} onClick={() => setShowCreate(true)}>
            Add Staff Account
          </Button>
        </div>
      }
    >
      <Card padding="p-0" className="overflow-hidden">
        {loading ? (
          <Spinner label="Loading staff accounts..." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-obsidian-900/90 text-[11px] uppercase tracking-wider text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="px-5 py-3 font-semibold">Staff Member</th>
                  <th className="px-5 py-3 font-semibold">Username</th>
                  <th className="px-5 py-3 font-semibold">Role</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Created</th>
                  <th className="px-5 py-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-800/30">
                    <td className="px-5 py-3 font-semibold text-white">
                      {u.full_name}
                      {u.id === currentUser?.id ? (
                        <span className="ml-2 text-[10px] font-bold uppercase text-purple-300">
                          (You)
                        </span>
                      ) : null}
                    </td>
                    <td className="px-5 py-3 font-mono text-xs text-cyan-300">@{u.username}</td>
                    <td className="px-5 py-3">
                      <Badge tone={roleTone(u.role)}>{ROLE_LABELS[u.role] || u.role}</Badge>
                    </td>
                    <td className="px-5 py-3">
                      <Badge tone={u.is_active ? 'green' : 'red'}>
                        {u.is_active ? 'ACTIVE' : 'DISABLED'}
                      </Badge>
                    </td>
                    <td className="px-5 py-3 text-xs text-slate-400 whitespace-nowrap">
                      {formatDateTime(u.created_at)}
                    </td>
                    <td className="px-5 py-3">
                      <div className="flex justify-end gap-2">
                        <Button
                          variant="secondary"
                          size="sm"
                          icon={KeyRound}
                          onClick={() => {
                            setResetTarget(u);
                            setNewPassword('');
                          }}
                        >
                          Reset Password
                        </Button>
                        {u.id !== currentUser?.id ? (
                          <Button
                            variant={u.is_active ? 'danger' : 'success'}
                            size="sm"
                            icon={Power}
                            onClick={() => handleToggleStatus(u)}
                          >
                            {u.is_active ? 'Deactivate' : 'Activate'}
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

      {/* Create User Modal */}
      <Modal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        title="Create Staff Account"
        subtitle="Use strong unique passwords for every operator and gate device."
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <Input
            label="Full Name"
            placeholder="e.g. Priya Nair"
            value={createForm.full_name}
            onChange={(e) => setCreateForm({ ...createForm, full_name: e.target.value })}
            required
          />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Input
              label="Username"
              placeholder="e.g. operator2"
              value={createForm.username}
              onChange={(e) =>
                setCreateForm({ ...createForm, username: e.target.value.toLowerCase() })
              }
              required
            />
            <Select
              label="Role"
              options={CREATE_ROLE_OPTIONS}
              value={createForm.role}
              onChange={(e) => setCreateForm({ ...createForm, role: e.target.value })}
            />
          </div>
          <Input
            label="Initial Password (min 8 characters)"
            type="password"
            placeholder="Enter strong password"
            value={createForm.password}
            onChange={(e) => setCreateForm({ ...createForm, password: e.target.value })}
            required
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="secondary" onClick={() => setShowCreate(false)}>
              Cancel
            </Button>
            <Button type="submit" icon={ShieldCheck} loading={creating}>
              Create Account
            </Button>
          </div>
        </form>
      </Modal>

      {/* Reset Password Modal */}
      <Modal
        open={!!resetTarget}
        onClose={() => setResetTarget(null)}
        title="Reset Staff Password"
        subtitle={resetTarget ? `Account: @${resetTarget.username}` : ''}
        size="sm"
      >
        <form onSubmit={handleResetPassword} className="space-y-4">
          <Input
            label="New Password (min 8 characters)"
            type="password"
            placeholder="Enter new strong password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
          />
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setResetTarget(null)}>
              Cancel
            </Button>
            <Button type="submit" loading={resetting} disabled={newPassword.length < 8}>
              Update Password
            </Button>
          </div>
        </form>
      </Modal>
    </AppShell>
  );
}
