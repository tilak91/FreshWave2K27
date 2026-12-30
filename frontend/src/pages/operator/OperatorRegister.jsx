import React, { useEffect, useState } from 'react';
import { UserPlus, CheckCircle2, AlertCircle, RotateCcw, Sparkles } from 'lucide-react';
import AppShell from '../../components/layout/AppShell';
import { OPERATOR_NAV } from './OperatorDashboard';
import { Card } from '../../components/common/Card';
import Button from '../../components/common/Button';
import { Input, Select } from '../../components/common/FormFields';
import DigitalPassCard from '../../components/pass/DigitalPassCard';
import api from '../../api/client';
import { useToast } from '../../context/ToastContext';
import { ACADEMIC_YEAR_OPTIONS, BRANCH_OPTIONS, PAYMENT_MODE_OPTIONS } from '../../utils/constants';
import { extractErrorMessage } from '../../utils/format';

const INITIAL_FORM = {
  full_name: '',
  email: '',
  roll_number: '',
  mobile_number: '',
  branch: BRANCH_OPTIONS[0],
  academic_year: ACADEMIC_YEAR_OPTIONS[0],
  payment_mode: 'Cash',
};

export default function OperatorRegister() {
  const toast = useToast();
  const [form, setForm] = useState(INITIAL_FORM);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [rollCheck, setRollCheck] = useState(null); // { exists, student_name, branch }
  const [issued, setIssued] = useState(null); // { student, pass_info, remaining_capacity }

  // Debounced duplicate roll number check
  useEffect(() => {
    const val = form.roll_number.trim();
    if (val.length < 3) {
      setRollCheck(null);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        const res = await api.get('/students/check-roll', { params: { roll_number: val } });
        setRollCheck(res.data);
      } catch {
        setRollCheck(null);
      }
    }, 350);
    return () => clearTimeout(timer);
  }, [form.roll_number]);

  const validate = () => {
    const errs = {};
    if (form.full_name.trim().length < 2) errs.full_name = 'Enter the student full name.';
    const emailVal = form.email.trim();
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(emailVal)) {
      errs.email = 'Enter a valid student email address.';
    }
    if (form.roll_number.trim().length < 2) errs.roll_number = 'Enter a valid roll number.';
    const digits = form.mobile_number.replace(/\D/g, '');
    if (digits.length < 10 || digits.length > 15) {
      errs.mobile_number = 'Enter a valid 10-15 digit mobile number.';
    }
    if (!form.branch) errs.branch = 'Select a branch.';
    if (!form.academic_year) errs.academic_year = 'Select an academic year.';
    if (!form.payment_mode || !['Cash', 'Online'].includes(form.payment_mode)) {
      errs.payment_mode = 'Select a payment mode.';
    }
    if (rollCheck?.exists) {
      errs.roll_number = `Already registered: ${rollCheck.student_name} (${rollCheck.branch})`;
    }
    setErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validate() || submitting) return;

    setSubmitting(true);
    try {
      const res = await api.post('/students', {
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        roll_number: form.roll_number.trim().toUpperCase(),
        mobile_number: form.mobile_number.trim(),
        branch: form.branch,
        academic_year: form.academic_year,
        payment_mode: form.payment_mode,
      });
      setIssued(res.data);
      toast.success(`Pass ${res.data.pass_info.pass_id} generated for ${res.data.student.full_name}!`);
      if (res.data.email_sent) {
        toast.info(`Entry pass PDF emailed to ${res.data.student.email}.`);
      } else if (res.data.email_message) {
        toast.error(res.data.email_message, 6500);
      }
    } catch (err) {
      const msg = extractErrorMessage(err, 'Could not register student.');
      toast.error(msg);
      if (err.response?.data?.code === 'DUPLICATE_ROLL_NUMBER') {
        setErrors((prev) => ({ ...prev, roll_number: msg }));
      }
    } finally {
      setSubmitting(false);
    }
  };

  const handleRegisterAnother = () => {
    setIssued(null);
    setForm(INITIAL_FORM);
    setErrors({});
    setRollCheck(null);
  };

  return (
    <AppShell
      navItems={OPERATOR_NAV}
      title="Register Student"
      subtitle="Manual student registration with automatic duplicate prevention & QR pass generation"
      headerActions={
        issued ? (
          <Button variant="secondary" size="sm" icon={RotateCcw} onClick={handleRegisterAnother}>
            Register Another
          </Button>
        ) : null
      }
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Registration Form */}
        <Card className="no-print lg:col-span-7">
          <div className="flex items-center gap-3 pb-4 mb-5 border-b border-slate-800">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-neon-purple/25 to-neon-blue/20 border border-purple-500/35 flex items-center justify-center text-purple-300">
              <UserPlus className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-lg font-bold text-white">Student Details</h2>
              <p className="text-xs text-slate-400">
                All fields are required. Roll numbers are normalized before duplicate checks.
              </p>
            </div>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label="Full Name"
              placeholder="e.g. Aarav Sharma"
              value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              error={errors.full_name}
              required
            />

            <Input
              label="Student Email"
              type="email"
              placeholder="e.g. aarav.sharma@college.edu"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              error={errors.email}
              hint="Entry pass PDF will be automatically sent to this email address."
              required
            />

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <Input
                  label="Roll Number"
                  placeholder="e.g. 26CSE001"
                  value={form.roll_number}
                  onChange={(e) => setForm({ ...form, roll_number: e.target.value.toUpperCase() })}
                  error={errors.roll_number}
                  autoCapitalize="characters"
                />
                {rollCheck && rollCheck.valid && !errors.roll_number ? (
                  <p
                    className={`mt-1.5 text-xs font-medium flex items-center gap-1.5 ${
                      rollCheck.exists ? 'text-rose-400' : 'text-emerald-400'
                    }`}
                  >
                    {rollCheck.exists ? (
                      <>
                        <AlertCircle className="h-3.5 w-3.5 shrink-0" />
                        Duplicate: {rollCheck.student_name}
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                        Roll number available ({rollCheck.normalized_roll_number})
                      </>
                    )}
                  </p>
                ) : null}
              </div>

              <Input
                label="Mobile Number"
                placeholder="e.g. 9876543210"
                inputMode="tel"
                value={form.mobile_number}
                onChange={(e) => setForm({ ...form, mobile_number: e.target.value })}
                error={errors.mobile_number}
              />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <Select
                label="Branch / Department"
                options={BRANCH_OPTIONS}
                value={form.branch}
                onChange={(e) => setForm({ ...form, branch: e.target.value })}
                error={errors.branch}
              />

              <Select
                label="Academic Year"
                options={ACADEMIC_YEAR_OPTIONS}
                value={form.academic_year}
                onChange={(e) => setForm({ ...form, academic_year: e.target.value })}
                error={errors.academic_year}
              />

              <Select
                label="Payment Mode"
                options={PAYMENT_MODE_OPTIONS}
                value={form.payment_mode}
                onChange={(e) => setForm({ ...form, payment_mode: e.target.value })}
                error={errors.payment_mode}
                required
              />
            </div>

            <div className="pt-3 flex flex-wrap gap-3">
              <Button
                type="submit"
                size="lg"
                icon={Sparkles}
                loading={submitting}
                disabled={rollCheck?.exists}
                className="flex-1 min-w-[200px]"
              >
                Register &amp; Generate Pass
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="lg"
                icon={RotateCcw}
                onClick={handleRegisterAnother}
              >
                Reset
              </Button>
            </div>
          </form>

          {issued ? (
            <div className="mt-5 rounded-2xl border border-emerald-500/35 bg-emerald-500/10 p-4 flex items-start gap-3">
              <CheckCircle2 className="h-5 w-5 text-emerald-300 shrink-0 mt-0.5" />
              <div className="text-xs text-emerald-100 leading-relaxed space-y-1">
                <p className="font-bold text-sm text-emerald-200">Registration Complete!</p>
                <p>
                  Student UID: <span className="font-mono">{issued.student.student_uid}</span> ·
                  Pass ID: <span className="font-mono">{issued.pass_info.pass_id}</span> · Payment:{' '}
                  <span className="font-semibold">{issued.student.payment_mode}</span> · Slots
                  remaining: <span className="font-bold">{issued.remaining_capacity}</span>
                </p>
                <p className={issued.email_sent ? 'text-emerald-200' : 'text-amber-200'}>
                  {issued.email_message ||
                    (issued.email_sent
                      ? `Pass PDF emailed to ${issued.student.email}.`
                      : 'Email delivery was not completed. Please download or print the pass.')}
                </p>
              </div>
            </div>
          ) : null}
        </Card>

        {/* Live Pass Preview Column */}
        <div className="lg:col-span-5 flex flex-col items-center">
          {issued ? (
            <DigitalPassCard student={issued.student} passInfo={issued.pass_info} showActions />
          ) : (
            <Card className="no-print w-full text-center py-14 border-dashed border-slate-700/70">
              <div className="h-14 w-14 mx-auto rounded-2xl bg-gradient-to-br from-neon-purple/20 to-neon-blue/20 border border-purple-500/30 flex items-center justify-center text-purple-300 mb-4">
                <Sparkles className="h-7 w-7" />
              </div>
              <h3 className="font-display text-lg font-bold text-white">Digital Pass Preview</h3>
              <p className="mt-1.5 text-xs text-slate-400 max-w-xs mx-auto leading-relaxed">
                Submit the registration form to automatically generate a cryptographically secure QR
                entry pass ready for PDF download and printing.
              </p>
            </Card>
          )}
        </div>
      </div>
    </AppShell>
  );
}
