import React, { useState } from 'react';
import { Search, IdCard, ShieldCheck, AlertTriangle, CheckCircle2, XCircle, RotateCcw } from 'lucide-react';
import api from '../../api/client';
import Button from '../common/Button';
import { Input } from '../common/FormFields';
import { PassStatusBadge } from '../common/Badge';
import { extractErrorMessage, formatDateTime, playFeedbackTone, triggerHaptic } from '../../utils/format';

export default function ManualVerification({ onConfirmed }) {
  const [rollInput, setRollInput] = useState('');
  const [lookingUp, setLookingUp] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [lookupData, setLookupData] = useState(null);
  const [lookupError, setLookupError] = useState('');
  const [idConfirmed, setIdConfirmed] = useState(false);

  const handleReset = () => {
    setRollInput('');
    setLookupData(null);
    setLookupError('');
    setIdConfirmed(false);
  };

  const handleLookup = async (e) => {
    e.preventDefault();
    const cleaned = rollInput.trim();
    if (cleaned.length < 2) {
      setLookupError('Please enter a valid roll number.');
      return;
    }

    setLookingUp(true);
    setLookupError('');
    setLookupData(null);
    setIdConfirmed(false);

    try {
      const res = await api.post('/entry/manual/lookup', { roll_number: cleaned });
      setLookupData(res.data);
      if (!res.data.eligible_for_entry) {
        playFeedbackTone('error');
        triggerHaptic('error');
      }
    } catch (err) {
      const status = err.response?.status;
      const body = err.response?.data;
      if (status === 404 && body?.result === 'NOT_FOUND') {
        setLookupError(body.message || 'No registered student found for this roll number.');
      } else {
        setLookupError(extractErrorMessage(err, 'Unable to look up roll number right now.'));
      }
      playFeedbackTone('error');
      triggerHaptic('error');
    } finally {
      setLookingUp(false);
    }
  };

  const handleConfirmEntry = async () => {
    if (!lookupData?.student || !idConfirmed || confirming) return;
    setConfirming(true);
    try {
      const res = await api.post('/entry/manual/confirm', {
        roll_number: lookupData.student.roll_number,
        id_card_confirmed: true,
      });
      playFeedbackTone('success');
      triggerHaptic('success');
      onConfirmed(res.data);
      handleReset();
    } catch (err) {
      const body = err.response?.data;
      playFeedbackTone('error');
      triggerHaptic('error');
      if (body && typeof body.approved === 'boolean') {
        onConfirmed(body);
        handleReset();
      } else {
        setLookupError(extractErrorMessage(err, 'Failed to confirm manual entry.'));
      }
    } finally {
      setConfirming(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Info Banner */}
      <div className="rounded-2xl border border-purple-500/30 bg-purple-500/10 p-4 flex items-start gap-3">
        <IdCard className="h-5 w-5 text-purple-300 shrink-0 mt-0.5" />
        <div className="text-xs text-purple-100/90 leading-relaxed">
          Use this mode if a student&apos;s QR code is damaged, missing, or their phone battery is
          dead. Always verify the student&apos;s <strong>physical College ID card</strong> before
          approving entry.
        </div>
      </div>

      {/* Lookup Form */}
      <form onSubmit={handleLookup} className="space-y-3">
        <Input
          label="Exact Roll Number"
          placeholder="e.g. 26CSE001"
          value={rollInput}
          onChange={(e) => setRollInput(e.target.value.toUpperCase())}
          icon={Search}
          autoCapitalize="characters"
          autoCorrect="off"
          spellCheck={false}
          className="text-base"
        />
        <Button
          type="submit"
          variant="primary"
          size="lg"
          icon={Search}
          loading={lookingUp}
          disabled={confirming}
          className="w-full"
        >
          Look Up Student
        </Button>
      </form>

      {lookupError ? (
        <div className="rounded-2xl border border-rose-500/50 bg-rose-950/60 p-4 flex items-start gap-3">
          <XCircle className="h-5 w-5 text-rose-400 shrink-0 mt-0.5" />
          <div className="flex-1 min-w-0">
            <p className="text-sm font-bold text-rose-200">Lookup Denied</p>
            <p className="text-xs text-rose-200/85 mt-0.5">{lookupError}</p>
          </div>
        </div>
      ) : null}

      {/* Lookup Result Card */}
      {lookupData && lookupData.student ? (
        <div
          className={`rounded-3xl border p-5 space-y-4 ${
            lookupData.eligible_for_entry
              ? 'border-cyan-500/50 bg-obsidian-900/95'
              : 'border-rose-500/60 bg-rose-950/40'
          }`}
        >
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                Matched Student Record
              </p>
              <h4 className="font-display text-xl font-bold text-white mt-0.5">
                {lookupData.student.full_name}
              </h4>
            </div>
            {lookupData.pass_info ? <PassStatusBadge status={lookupData.pass_info.status} /> : null}
          </div>

          <div className="grid grid-cols-2 gap-3 rounded-2xl bg-black/35 border border-white/10 p-3.5 text-sm">
            <div>
              <p className="text-[10px] uppercase tracking-wider text-slate-400">Roll Number</p>
              <p className="font-mono font-semibold text-cyan-300 mt-0.5">
                {lookupData.student.roll_number}
              </p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-wider text-slate-400">Pass ID</p>
              <p className="font-mono font-semibold text-purple-300 mt-0.5 text-xs">
                {lookupData.pass_info?.pass_id || '—'}
              </p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-wider text-slate-400">Branch</p>
              <p className="text-xs font-semibold text-slate-100 mt-0.5">
                {lookupData.student.branch}
              </p>
            </div>
            <div>
              <p className="text-[10px] uppercase tracking-wider text-slate-400">Academic Year</p>
              <p className="text-xs font-semibold text-slate-100 mt-0.5">
                {lookupData.student.academic_year}
              </p>
            </div>
          </div>

          {lookupData.eligible_for_entry ? (
            <>
              <label className="flex items-start gap-3 rounded-2xl border border-amber-500/40 bg-amber-500/10 p-4 cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={idConfirmed}
                  onChange={(e) => setIdConfirmed(e.target.checked)}
                  className="mt-0.5 h-5 w-5 rounded border-amber-400 bg-obsidian-950 text-emerald-500 focus:ring-emerald-400"
                />
                <span className="text-xs sm:text-sm text-amber-100 leading-snug font-medium">
                  I have physically inspected this student&apos;s valid{' '}
                  <strong>College ID card</strong> and confirmed the name, photo, and roll number
                  match the record above.
                </span>
              </label>

              <div className="flex flex-col sm:flex-row gap-2.5">
                <Button
                  variant="success"
                  size="lg"
                  icon={CheckCircle2}
                  disabled={!idConfirmed || confirming}
                  loading={confirming}
                  onClick={handleConfirmEntry}
                  className="flex-1"
                >
                  Confirm Manual Entry
                </Button>
                <Button variant="secondary" size="lg" icon={RotateCcw} onClick={handleReset}>
                  Clear
                </Button>
              </div>
            </>
          ) : (
            <div className="space-y-3">
              <div className="flex items-start gap-2.5 rounded-2xl bg-rose-500/15 border border-rose-500/40 p-3.5 text-rose-200 text-sm">
                <AlertTriangle className="h-5 w-5 shrink-0 mt-0.5" />
                <div>
                  <p className="font-bold">{lookupData.message}</p>
                  {lookupData.checked_in_at ? (
                    <p className="text-xs mt-1 font-mono text-rose-100">
                      Previous check-in: {formatDateTime(lookupData.checked_in_at)}
                    </p>
                  ) : null}
                </div>
              </div>
              <Button variant="secondary" icon={RotateCcw} onClick={handleReset} className="w-full">
                Check Another Student
              </Button>
            </div>
          )}
        </div>
      ) : null}

      <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
        <ShieldCheck className="h-3.5 w-3.5 text-slate-400 shrink-0" />
        Every manual lookup and confirmation attempt is rate-limited and permanently audited.
      </p>
    </div>
  );
}
