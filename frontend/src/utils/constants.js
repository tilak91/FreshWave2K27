export const ROLES = {
  ADMIN: 'ADMIN',
  REGISTRATION_OPERATOR: 'REGISTRATION_OPERATOR',
  GATE_STAFF: 'GATE_STAFF',
};

export const ROLE_LABELS = {
  ADMIN: 'Administrator',
  REGISTRATION_OPERATOR: 'Registration Operator',
  GATE_STAFF: 'Gate Staff',
};

export const ROLE_HOME = {
  ADMIN: '/admin',
  REGISTRATION_OPERATOR: '/operator',
  GATE_STAFF: '/gate',
};

export const BRANCH_OPTIONS = [
  'CSE',
  'CSE – Cyber Security',
  'CSE – AI & ML',
  'CSE – Data Science',
  'ECE',
  'EEE',
  'Mechanical',
  'Civil',
  'Computer Science & Engineering (CSE)',
  'Information Technology (IT)',
  'Electronics & Communication (ECE)',
  'Electrical Engineering (EE)',
  'Mechanical Engineering (ME)',
  'Civil Engineering (CE)',
  'Chemical Engineering',
  'Biotechnology',
  'Other',
];

export const ACADEMIC_YEAR_OPTIONS = [
  '1st Year (2026-27)',
  '2nd Year',
  '1st Year MCA',
  '1st Year MBA',
  '1st Year M.Tech',
  'Other',
];

export const PAYMENT_MODE_OPTIONS = [
  { value: 'Cash', label: 'Cash' },
  { value: 'Online', label: 'Online' },
];

export const PASS_STATUS_OPTIONS = [
  { value: '', label: 'All Pass Statuses' },
  { value: 'ACTIVE', label: 'Active (Unused)' },
  { value: 'USED', label: 'Checked In (Used)' },
  { value: 'REVOKED', label: 'Revoked' },
];

export const ENTRY_METHOD_OPTIONS = [
  { value: '', label: 'All Verification Methods' },
  { value: 'QR_SCAN', label: 'QR Scan' },
  { value: 'MANUAL_ROLL_NUMBER', label: 'Manual Roll Number' },
];
