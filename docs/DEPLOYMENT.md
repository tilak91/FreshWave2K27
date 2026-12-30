# Deployment Guide — Neon PostgreSQL, Render & Vercel

## 1. Database Setup (Neon PostgreSQL)

1. Sign in to [Neon](https://neon.tech) and create a new project (e.g., `freshwave-2026`).
2. Copy the **Pooled** or **Direct** PostgreSQL connection string.
3. Convert the scheme to use Psycopg 3 if needed (the backend also auto-normalizes `postgres://` and `postgresql://`):
   ```text
   postgresql+psycopg://USER:PASSWORD@HOST/DBNAME?sslmode=require
   ```
4. Keep this URL secret — never commit it to GitHub.

## 2. Backend Deployment (Render)

1. Push the repository to GitHub (verify `.env` files are ignored by `.gitignore`).
2. In [Render](https://render.com), click **New + → Blueprint** (uses `backend/render.yaml`) or create a **Web Service**:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/api/health`
3. Configure **Environment Variables** on Render:
   - `ENVIRONMENT=production`
   - `DEBUG=false`
   - `DATABASE_URL=<your Neon connection string>`
   - `SECRET_KEY=<generate 48-byte random string>`
   - `QR_TOKEN_PEPPER=<generate separate 48-byte random string>`
   - `CORS_ORIGINS=https://your-frontend.vercel.app` (comma-separated, no wildcard `*` in production)
   - `ACCESS_TOKEN_EXPIRE_MINUTES=480`
4. Generate strong secrets with:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```
5. Deploy and verify `https://<your-render-service>.onrender.com/api/health` returns `{"status": "ok", "database": "connected", ...}`.
6. Bootstrap your **Admin** account via Render Shell (one-time):
   ```bash
   python scripts/create_initial_users.py --interactive
   ```
   After logging into the Admin dashboard, create the **two Registration Operator** accounts and **Gate Staff** accounts from **Staff Accounts**.

> **Note on Multi-Worker Rate Limiting**: The built-in sliding-window rate limiter is in-memory per process. If you scale beyond 1 worker/instance, replace `app/core/rate_limit.py` with a Redis-backed limiter.

## 3. Frontend Deployment (Vercel)

1. In [Vercel](https://vercel.com), import the GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Confirm Framework Preset is **Vite** (`npm run build`, output `dist`).
4. Add Environment Variable:
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api`
5. Deploy. `frontend/vercel.json` automatically configures SPA fallback rewrites, security headers, and `Permissions-Policy: camera=(self)` for mobile QR scanning.
6. Return to Render and confirm `CORS_ORIGINS` matches your exact Vercel production URL (including `https://`, without trailing slash).

## 4. Production Verification Checklist

- [ ] Admin login works and dashboard loads live statistics.
- [ ] Event settings updated (College Name, Event Date, Venue, Capacity).
- [ ] Operator 1 and Operator 2 created and can register students simultaneously.
- [ ] Gate Staff account created and camera scanner works over HTTPS on Android Chrome.
- [ ] Test student registered, PDF pass downloaded, QR scanned (approved), scanned again (rejected).
- [ ] Test manual roll-number verification, physical ID confirmation, and verify duplicate QR scan is subsequently rejected.
- [ ] Test CSV exports from Admin dashboard.
