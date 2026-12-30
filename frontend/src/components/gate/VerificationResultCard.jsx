import React from 'react';
import { CheckCircle2, ShieldAlert, XCircle, RotateCcw, Clock, QrCode, UserCheck } from 'lucide-react';
import Button from '../common/Button';
import { formatDateTime, formatMethodLabel } from '../../utils/format';

export default function VerificationResultCard({ result, onReset }) {
  if (!result) return null;

  const isApproved = result.approved === true;
  const isManual = result.verification_method === 'MANUAL_ROLL_NUMBER';

  const headerTitle = isApproved
    ? isManual
      ? 'ENTRY APPROVED – MANUAL VERIFICATION'
      : 'ENTRY APPROVED'
    : result.result === 'ALREADY_CHECKED_IN'
    ? 'ALREADY CHECKED IN'
    : result.result === 'REVOKED'
    ? 'ENTRY DENIED – PASS REVOKED'
    : result.result === 'NOT_FOUND'
    ? 'STUDENT NOT FOUND'
    : 'INVALID PASS';

  const Icon = isApproved ? CheckCircle2 : result.result === 'REVOKED' ? ShieldAlert : XCircle;

  return (
    <div
      className={`rounded-3xl border-2 p-5 sm:p-6 transition-all ${
        isApproved
          ? 'bg-emerald-950/60 border-emerald-400/70 shadow-glow-green'
          : 'bg-rose-950/60 border-rose-400/70 shadow-glow-red'
      }`}
    >
      <div className="flex flex-col items-center text-center">
        <div
          className={`h-16 w-16 rounded-2xl flex items-center justify-center mb-3 ${
            isApproved ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
          }`}
        >
          <Icon className="h-10 w-10" />
        </div>
        <h3
          className={`font-display text-xl sm:text-2xl font-bold tracking-tight ${
            isApproved ? 'text-emerald-200' : 'text-rose-200'
          }`}
        >
          {headerTitle}
        </h3>
        <div className="mt-2 inline-flex items-center gap-1.5 rounded-full bg-black/30 px-3 py-1 text-[11px] font-semibold uppercase tracking-wider text-slate-200">
          {isManual ? <UserCheck className="h-3.5 w-3.5 text-purple-300" /> : <QrCode className="h-3.5 w-3.5 text-cyan-300" />}
          {formatMethodLabel(result.verification_method)}
        </div>
        {!isApproved && result.message && result.message !== headerTitle ? (
          <p className="mt-2 text-sm text-rose-200/90">{result.message}</p>
        ) : null}
      </div>

      {result.student ? (
        <div className="mt-5 rounded-2xl bg-black/35 border border-white/10 p-4 space-y-2.5 text-sm">
          <div className="flex justify-between gap-2">
            <span className="text-slate-400">Student Name</span>
            <span className="font-semibold text-white text-right">{result.student.full_name}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-slate-400">Roll Number</span>
            <span className="font-mono font-semibold text-cyan-300">{result.student.roll_number}</span>
          </div>
          <div className="flex justify-between gap-2">
            <span className="text-slate-400">Branch</span>
            <span className="font-medium text-slate-100 text-right">{result.student.branch}</span>
          </div>
          {result.student.academic_year ? (
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Academic Year</span>
              <span className="font-medium text-slate-100 text-right">{result.student.academic_year}</span>
            </div>
          ) : null}
          {result.pass_info?.pass_id ? (
            <div className="flex justify-between gap-2">
              <span className="text-slate-400">Pass ID</span>
              <span className="font-mono font-semibold text-purple-300">{result.pass_info.pass_id}</span>
            </div>
          ) : null}
          {result.checked_in_at ? (
            <div className="flex justify-between items-center gap-2 pt-2 border-t border-white/10">
              <span className="text-slate-400 flex items-center gap-1">
                <Clock className="h-3.5 w-3.5" />
                {isApproved ? 'Checked-In At' : 'Previous Check-In'}
              </span>
              <span className="font-mono text-xs text-amber-200 font-semibold text-right">
                {formatDateTime(result.checked_in_at)}
              </span>
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="mt-5">
        <Button
          variant={isApproved ? 'success' : 'secondary'}
          size="lg"
          icon={RotateCcw}
          onClick={onReset}
          className="w-full"
        >
          {isManual ? 'Verify Next Student' : 'Scan Next Pass'}
        </Button>
      </div>
    </div>
  );
}
