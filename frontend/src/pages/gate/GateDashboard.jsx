import React, { useState } from 'react';
import { QrCode, UserCheck, History, ShieldCheck } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import QRScanner from '../../components/gate/QRScanner';
import ManualVerification from '../../components/gate/ManualVerification';
import VerificationResultCard from '../../components/gate/VerificationResultCard';
import { Card } from '../../components/common/Card';
import api from '../../api/client';
import { extractErrorMessage, playFeedbackTone, triggerHaptic } from '../../utils/format';

export const GATE_NAV = [
  { to: '/gate', label: 'Entry Verification', icon: QrCode, end: true },
  { to: '/gate/history', label: 'My Scan History', icon: History },
];

export default function GateDashboard() {
  const [mode, setMode] = useState('qr'); // 'qr' | 'manual'
  const [verifying, setVerifying] = useState(false);
  const [result, setResult] = useState(null);
  const [scanError, setScanError] = useState('');

  const handleQrScan = async (decodedText) => {
    setVerifying(true);
    setScanError('');
    try {
      const res = await api.post('/entry/qr/verify', { qr_token: decodedText });
      playFeedbackTone('success');
      triggerHaptic('success');
      setResult(res.data);
    } catch (err) {
      const body = err.response?.data;
      playFeedbackTone('error');
      triggerHaptic('error');
      if (body && typeof body.approved === 'boolean') {
        setResult(body);
      } else {
        setScanError(extractErrorMessage(err, 'Verification request failed.'));
      }
    } finally {
      setVerifying(false);
    }
  };

  const handleSwitchMode = (nextMode) => {
    setMode(nextMode);
    setResult(null);
    setScanError('');
  };

  return (
    <AppShell
      navItems={GATE_NAV}
      title="Gate Entry Verification"
      subtitle="Mobile-first QR scanner & manual College ID verification"
      headerActions={
        <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/35 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-300">
          <ShieldCheck className="h-3.5 w-3.5" />
          One-Time Atomic Check-In
        </span>
      }
    >
      <div className="max-w-lg mx-auto space-y-5">
        {/* Prominent Mode Switcher */}
        <div className="grid grid-cols-2 gap-2 p-1.5 rounded-2xl bg-obsidian-900 border border-slate-700/70">
          <button
            type="button"
            onClick={() => handleSwitchMode('qr')}
            className={`flex items-center justify-center gap-2 rounded-xl py-3.5 px-3 text-xs sm:text-sm font-bold tracking-wide transition-all ${
              mode === 'qr'
                ? 'bg-gradient-to-r from-neon-purple to-neon-blue text-white shadow-glow-purple'
                : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
            }`}
          >
            <QrCode className="h-4 w-4 shrink-0" />
            SCAN QR CODE
          </button>
          <button
            type="button"
            onClick={() => handleSwitchMode('manual')}
            className={`flex items-center justify-center gap-2 rounded-xl py-3.5 px-3 text-xs sm:text-sm font-bold tracking-wide transition-all ${
              mode === 'manual'
                ? 'bg-gradient-to-r from-neon-purple to-neon-blue text-white shadow-glow-purple'
                : 'text-slate-400 hover:text-white hover:bg-slate-800/60'
            }`}
          >
            <UserCheck className="h-4 w-4 shrink-0" />
            MANUAL CHECK
          </button>
        </div>

        {/* Active Panel */}
        {result ? (
          <VerificationResultCard
            result={result}
            onReset={() => {
              setResult(null);
              setScanError('');
            }}
          />
        ) : mode === 'qr' ? (
          <Card padding="p-4 sm:p-5">
            {verifying ? (
              <div className="py-16 text-center space-y-3">
                <div className="h-10 w-10 mx-auto rounded-full border-4 border-neon-purple border-t-transparent animate-spin" />
                <p className="text-sm font-semibold text-white">Validating pass on server...</p>
              </div>
            ) : (
              <QRScanner onScanSuccess={handleQrScan} disabled={verifying} />
            )}
            {scanError ? (
              <div className="mt-4 rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">
                {scanError}
              </div>
            ) : null}
          </Card>
        ) : (
          <Card padding="p-4 sm:p-5">
            <ManualVerification onConfirmed={(data) => setResult(data)} />
          </Card>
        )}
      </div>
    </AppShell>
  );
}
