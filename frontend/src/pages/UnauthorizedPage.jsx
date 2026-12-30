import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldBan } from 'lucide-react';
import Button from '../components/common/Button';
import { useAuth } from '../context/AuthContext';
import { ROLE_HOME } from '../utils/constants';

export default function UnauthorizedPage() {
  const { user } = useAuth();
  const home = user ? ROLE_HOME[user.role] || '/login' : '/login';

  return (
    <div className="min-h-screen bg-obsidian-950 flex items-center justify-center p-6 text-center">
      <div className="max-w-md glass-panel p-8 border-rose-500/30">
        <div className="h-14 w-14 mx-auto rounded-2xl bg-rose-500/15 border border-rose-500/30 flex items-center justify-center text-rose-300 mb-4">
          <ShieldBan className="h-7 w-7" />
        </div>
        <h1 className="font-display text-2xl font-bold text-white">Access Denied</h1>
        <p className="mt-2 text-sm text-slate-400">
          Your role does not have permission to access this dashboard area.
        </p>
        <div className="mt-6">
          <Link to={home}>
            <Button variant="primary">Go to My Dashboard</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
