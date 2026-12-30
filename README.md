# FreshWave 2026 — Event Registration & QR Entry Management System

A production-ready college Freshers Party registration, digital pass generation, QR scanning, and manual roll-number entry verification platform built with **React + Vite + Tailwind CSS**, **FastAPI + SQLAlchemy 2 + Alembic**, and **Neon PostgreSQL**.

## Key Features

- **Role-Based Access Control (RBAC)**:
  - **Admin** — Live auto-refreshing analytics, QR vs Manual entry breakdown, student & pass management (edit, revoke, replacement pass issuance), staff account management, event settings & capacity control, audit log explorer, and CSV exports.
  - **Registration Operator** — Desktop-optimized manual student registration with real-time normalized duplicate detection, transactional capacity enforcement, instant digital pass preview, ReportLab PDF pass download, and browser printing.
  - **Gate Staff** — Android mobile-first interface with two prominent modes: **Camera QR Scanner** (`html5-qrcode`) and **Manual Verification** (exact normalized roll-number lookup + mandatory physical College ID confirmation).
- **Security Architecture**:
  - Argon2id password hashing (`argon2-cffi`) and JWT bearer authentication (`PyJWT`).
  - Cryptographically random QR tokens (`FW26-<256-bit urlsafe>`) containing **zero PII**.
  - **Raw QR tokens are never stored in the database** — only keyed HMAC-SHA256 digests (`qr_token_hash`).
  - Atomic database check-in (`UPDATE passes SET status='USED' WHERE id=:id AND status='ACTIVE'`) prevents double-entry across concurrent QR scans and manual verifications.
  - Partial unique index guarantees at most one `ACTIVE` pass per student at the PostgreSQL level.
  - Unique constraint on `normalized_roll_number` blocks duplicate registrations even when two operators submit simultaneously.
  - Rate limiting on login, QR verification, and manual lookup endpoints.
  - Formula-injection protection on CSV exports.
  - Complete audit logging for administrative actions and **every** manual verification attempt.

## Project Structure

```text
FreshWave2K27/
├── backend/              # FastAPI + SQLAlchemy 2 + Alembic + ReportLab + Pytest
│   ├── app/
│   │   ├── api/          # Role-protected route modules
│   │   ├── core/         # Config, DB, security, rate limiting, logging
│   │   ├── models/       # SQLAlchemy 2 ORM models
│   │   ├── schemas/      # Pydantic request/response schemas
│   │   └── services/     # Transactional business logic, QR & PDF generation
│   ├── alembic/          # Database migrations (PostgreSQL & SQLite compatible)
│   ├── scripts/          # Secure account bootstrap CLI
│   ├── tests/            # Automated pytest suite
│   ├── render.yaml       # Render deployment blueprint
│   └── requirements.txt
├── frontend/             # React 18 + Vite + Tailwind CSS + html5-qrcode
│   ├── src/
│   │   ├── api/          # Axios client with JWT interceptors
│   │   ├── components/   # Reusable UI, DigitalPassCard, QRScanner, ManualVerification
│   │   ├── context/      # Auth, Event Branding, and Toast contexts
│   │   └── pages/        # Admin, Operator, and Gate dashboards
│   ├── vercel.json       # Vercel SPA routing & security headers
│   └── package.json
└── docs/
    ├── DEPLOYMENT.md     # Neon + Render + Vercel deployment guide
    ├── OPERATIONS.md     # Account creation, QR scanning & manual verification guide
    └── TROUBLESHOOTING.md
```

## Quick Start (Local Development)

### 1. Backend Setup

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements-dev.txt
copy .env.example .env   # Windows (or `cp .env.example .env` on macOS/Linux)
```

For quick local testing without PostgreSQL, set in `backend/.env`:
```env
DATABASE_URL=sqlite:///./freshwave_dev.db
```
For PostgreSQL / Neon, set your `postgresql+psycopg://...` connection string and run migrations:
```bash
alembic upgrade head
```

Create initial staff accounts (interactive, secure password prompt):
```bash
python scripts/create_initial_users.py --interactive
```

Run the API server:
```bash
uvicorn app.main:app --reload --port 8000
```
API docs (non-production): `http://127.0.0.1:8000/api/docs`

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api` requests to `http://127.0.0.1:8000` automatically.

### 3. Run Backend Tests

```bash
cd backend
pytest
```

## Documentation

- [Deployment Guide (Neon + Render + Vercel)](docs/DEPLOYMENT.md)
- [Operations Guide (Staff Accounts, QR Scanning & Manual Verification)](docs/OPERATIONS.md)
- [Troubleshooting Guide](docs/TROUBLESHOOTING.md)
