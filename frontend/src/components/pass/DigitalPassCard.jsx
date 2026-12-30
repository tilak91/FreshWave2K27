import React, { useState } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import { Download, Printer, ShieldAlert, CalendarDays, MapPin, Sparkles } from 'lucide-react';
import api from '../../api/client';
import Button from '../common/Button';
import { useEvent } from '../../context/EventContext';
import { useToast } from '../../context/ToastContext';
import { extractErrorMessage, triggerBlobDownload } from '../../utils/format';

export default function DigitalPassCard({ student, passInfo, showActions = true }) {
  const { eventInfo } = useEvent();
  const toast = useToast();
  const [downloading, setDownloading] = useState(false);

  const branding = eventInfo?.branding_settings || {};
  const footerText =
    branding.pass_footer || 'Valid physical College ID card mandatory for entry. Non-transferable.';

  const handleDownloadPdf = async () => {
    if (!passInfo?.qr_token) return;
    setDownloading(true);
    try {
      const res = await api.post(
        `/passes/${encodeURIComponent(passInfo.pass_id)}/pdf`,
        { qr_token: passInfo.qr_token },
        { responseType: 'blob' }
      );
      const filename = `FreshWave2026_${student.normalized_roll_number || student.roll_number}_${passInfo.pass_id}.pdf`;
      triggerBlobDownload(new Blob([res.data], { type: 'application/pdf' }), filename);
      toast.success('PDF entry pass downloaded.');
    } catch (err) {
      toast.error(extractErrorMessage(err, 'Failed to download PDF pass.'));
    } finally {
      setDownloading(false);
    }
  };

  const handlePrint = () => {
    window.print();
  };

  if (!student || !passInfo) return null;

  return (
    <div className="flex flex-col items-center gap-4 w-full">
      {/* Portrait Futuristic Entry Pass */}
      <div className="print-pass-only w-full max-w-[360px]">
        <div className="relative w-full overflow-hidden rounded-3xl border border-purple-500/35 bg-[#070812] shadow-glow-purple">
          {/* Top ambient glow */}
          <div className="absolute -top-16 -left-16 h-44 w-44 rounded-full bg-neon-purple/25 blur-3xl pointer-events-none" />
          <div className="absolute top-4 -right-14 h-44 w-44 rounded-full bg-neon-blue/25 blur-3xl pointer-events-none" />

          {/* Neon gradient top strip */}
          <div className="h-2 w-full bg-gradient-to-r from-neon-purple via-indigo-500 to-neon-cyan" />

          <div className="relative p-6 flex flex-col items-center text-center">
            {/* College & Event Header */}
            <p className="text-[10px] font-bold uppercase tracking-[0.2em] text-cyan-300/95">
              {eventInfo?.college_name}
            </p>
            <h2 className="mt-1.5 font-display text-[26px] font-bold tracking-tight text-white leading-none flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-neon-purple shrink-0" />
              {eventInfo?.event_name}
            </h2>
            <p className="mt-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] text-purple-300">
              {eventInfo?.tagline}
            </p>

            {/* Category Badge */}
            <span className="mt-4 inline-flex items-center rounded-full border border-purple-400/50 bg-purple-500/15 px-4 py-1 text-[11px] font-bold uppercase tracking-widest text-purple-200">
              {passInfo.category || eventInfo?.pass_category || 'FRESHERS PASS'}
            </span>

            {/* Attendee Details Panel */}
            <div className="mt-5 w-full rounded-2xl border border-slate-700/60 bg-[#101326]/90 p-4 text-left space-y-3">
              <div>
                <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                  Attendee
                </p>
                <p className="mt-0.5 font-display text-lg font-bold text-white leading-tight truncate">
                  {student.full_name}
                </p>
              </div>
              <div className="h-px bg-slate-800" />
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Roll Number
                  </p>
                  <p className="mt-0.5 font-mono text-sm font-semibold text-cyan-300 truncate">
                    {student.roll_number}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Pass ID
                  </p>
                  <p className="mt-0.5 font-mono text-xs font-semibold text-purple-300 truncate">
                    {passInfo.pass_id}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Branch
                  </p>
                  <p className="mt-0.5 text-xs font-semibold text-slate-100 truncate">
                    {student.branch}
                  </p>
                </div>
                <div>
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                    Academic Year
                  </p>
                  <p className="mt-0.5 text-xs font-semibold text-slate-100 truncate">
                    {student.academic_year}
                  </p>
                </div>
              </div>
            </div>

            {/* High-Contrast QR Frame */}
            <div className="mt-5 p-3 rounded-2xl bg-white border-2 border-neon-blue shadow-glow-blue">
              {passInfo.qr_token ? (
                <QRCodeSVG
                  value={passInfo.qr_token}
                  size={172}
                  level="H"
                  includeMargin={false}
                  fgColor="#05050A"
                  bgColor="#FFFFFF"
                />
              ) : (
                <div className="h-[172px] w-[172px] flex flex-col items-center justify-center bg-slate-100 text-slate-700 p-4 rounded-xl text-center">
                  <ShieldAlert className="h-8 w-8 mb-2 text-amber-600" />
                  <p className="text-xs font-semibold">QR token is not stored on server for security.</p>
                </div>
              )}
            </div>
            <p className="mt-2.5 text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">
              One-Time Entry QR Pass
            </p>

            {/* Event Meta Footer */}
            <div className="mt-4 w-full border-t border-dashed border-slate-700/80 pt-3.5 grid grid-cols-2 gap-2 text-left">
              <div className="min-w-0">
                <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-400 flex items-center gap-1">
                  <CalendarDays className="h-3 w-3 text-cyan-400" /> Date & Time
                </p>
                <p className="mt-0.5 text-[11px] font-semibold text-white truncate">
                  {eventInfo?.event_date}
                </p>
              </div>
              <div className="min-w-0 text-right">
                <p className="text-[9px] font-semibold uppercase tracking-wider text-slate-400 flex items-center justify-end gap-1">
                  <MapPin className="h-3 w-3 text-purple-400" /> Venue
                </p>
                <p className="mt-0.5 text-[11px] font-semibold text-white truncate">
                  {eventInfo?.venue}
                </p>
              </div>
            </div>

            {/* Mandatory Disclaimer */}
            <div className="mt-4 w-full rounded-xl bg-obsidian-900/90 border border-slate-800 px-3 py-2">
              <p className="text-[10px] font-medium leading-snug text-slate-300">
                {footerText}
              </p>
            </div>
          </div>
        </div>
      </div>

      {/* Action Buttons & Security Notice */}
      {showActions && passInfo.qr_token ? (
        <div className="no-print w-full max-w-[360px] space-y-3">
          <div className="grid grid-cols-2 gap-2.5">
            <Button
              variant="primary"
              icon={Download}
              loading={downloading}
              onClick={handleDownloadPdf}
              className="w-full"
            >
              Download PDF
            </Button>
            <Button
              variant="secondary"
              icon={Printer}
              onClick={handlePrint}
              className="w-full"
            >
              Print Pass
            </Button>
          </div>
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-[11px] text-amber-200 leading-relaxed">
            <strong className="font-semibold">Security note:</strong> Raw QR tokens are never stored
            in the database. Download or print this pass now. If lost later, an Administrator can
            revoke it and issue a replacement pass.
          </div>
        </div>
      ) : null}
    </div>
  );
}
