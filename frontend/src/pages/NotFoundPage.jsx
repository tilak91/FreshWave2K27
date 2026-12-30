import React from 'react';
import { Link } from 'react-router-dom';
import { Compass } from 'lucide-react';
import Button from '../components/common/Button';

export default function NotFoundPage() {
  return (
    <div className="min-h-screen bg-obsidian-950 flex items-center justify-center p-6 text-center">
      <div className="max-w-md glass-panel p-8">
        <div className="h-14 w-14 mx-auto rounded-2xl bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-300 mb-4">
          <Compass className="h-7 w-7" />
        </div>
        <h1 className="font-display text-3xl font-bold text-white">404</h1>
        <p className="mt-2 text-sm text-slate-400">The page you requested does not exist.</p>
        <div className="mt-6">
          <Link to="/">
            <Button variant="primary">Return Home</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
