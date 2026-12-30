import React, { useEffect, useRef, useState } from 'react';
import { Html5Qrcode } from 'html5-qrcode';
import { Camera, CameraOff, Loader2, RefreshCw } from 'lucide-react';
import Button from '../common/Button';

export default function QRScanner({ onScanSuccess, disabled = false }) {
  const containerId = 'freshwave-qr-reader';
  const scannerRef = useRef(null);
  const busyRef = useRef(false);
  const [status, setStatus] = useState('idle'); // idle | starting | active | error
  const [errorMsg, setErrorMsg] = useState('');

  const stopScanner = async () => {
    const instance = scannerRef.current;
    scannerRef.current = null;
    if (instance) {
      try {
        if (instance.isScanning) {
          await instance.stop();
        }
        await instance.clear();
      } catch {
        // Ignore teardown errors when camera already closed
      }
    }
    setStatus('idle');
  };

  const startScanner = async () => {
    if (scannerRef.current || status === 'starting') return;
    setStatus('starting');
    setErrorMsg('');
    busyRef.current = false;

    try {
      const html5QrCode = new Html5Qrcode(containerId, { verbose: false });
      scannerRef.current = html5QrCode;

      await html5QrCode.start(
        { facingMode: 'environment' },
        {
          fps: 12,
          qrbox: (viewfinderWidth, viewfinderHeight) => {
            const minEdge = Math.min(viewfinderWidth, viewfinderHeight);
            const size = Math.max(180, Math.min(280, Math.floor(minEdge * 0.72)));
            return { width: size, height: size };
          },
          aspectRatio: 1.0,
        },
        async (decodedText) => {
          if (busyRef.current || disabled) return;
          busyRef.current = true;
          // Pause camera briefly while verifying on backend
          try {
            await stopScanner();
          } catch {
            // ignore
          }
          await onScanSuccess(decodedText);
        },
        () => {
          // Ignore per-frame decode misses
        }
      );

      setStatus('active');
    } catch (err) {
      scannerRef.current = null;
      setStatus('error');
      const msg = String(err?.message || err || '');
      if (msg.toLowerCase().includes('permission') || msg.toLowerCase().includes('notallowed')) {
        setErrorMsg(
          'Camera permission was denied. Allow camera access in your browser settings, or use Manual Verification.'
        );
      } else if (msg.toLowerCase().includes('notfound') || msg.toLowerCase().includes('device')) {
        setErrorMsg('No camera detected on this device. Use Manual Verification with roll number.');
      } else {
        setErrorMsg('Could not start camera scanner. Ensure HTTPS is active and try again.');
      }
    }
  };

  useEffect(() => {
    startScanner();
    return () => {
      stopScanner();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="space-y-4">
      <div className="relative overflow-hidden rounded-3xl border border-slate-700/70 bg-black min-h-[300px] sm:min-h-[360px] flex items-center justify-center">
        <div id={containerId} className="w-full" />

        {status === 'starting' ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-obsidian-950/90 text-slate-300 gap-3 p-6 text-center">
            <Loader2 className="h-8 w-8 animate-spin text-neon-purple" />
            <p className="text-sm font-medium">Activating rear camera...</p>
          </div>
        ) : null}

        {status === 'error' ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-obsidian-950/95 text-center p-6 gap-3">
            <div className="h-12 w-12 rounded-2xl bg-rose-500/15 border border-rose-500/30 flex items-center justify-center text-rose-300">
              <CameraOff className="h-6 w-6" />
            </div>
            <p className="text-sm font-semibold text-white">Camera Unavailable</p>
            <p className="text-xs text-slate-400 max-w-xs">{errorMsg}</p>
            <Button variant="secondary" icon={RefreshCw} onClick={startScanner} size="sm">
              Retry Camera
            </Button>
          </div>
        ) : null}

        {status === 'idle' ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center bg-obsidian-950/90 text-center p-6 gap-3">
            <Camera className="h-10 w-10 text-cyan-400" />
            <p className="text-sm font-medium text-slate-200">Camera paused</p>
            <Button variant="primary" icon={Camera} onClick={startScanner}>
              Start Scanner
            </Button>
          </div>
        ) : null}
      </div>

      <div className="flex items-center justify-between gap-3">
        <p className="text-xs text-slate-400">
          Align the student&apos;s QR pass inside the frame. Verification is automatic.
        </p>
        {status === 'active' ? (
          <Button variant="secondary" size="sm" icon={CameraOff} onClick={stopScanner}>
            Stop
          </Button>
        ) : null}
      </div>
    </div>
  );
}
