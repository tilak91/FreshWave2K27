# Troubleshooting Guide

## Camera Scanner Won't Start on Mobile
- **HTTPS Required**: Mobile browsers block `getUserMedia` camera APIs on plain `http://` (except `localhost`). Ensure you open the deployed `https://` Vercel URL.
- **Permissions**: Check Android Chrome → Settings → Site settings → Camera and allow access for the app domain.
- **Fallback**: Switch to **MANUAL CHECK** to verify students using their exact roll number + physical College ID card.

## CORS Errors in Browser Console
- Verify `CORS_ORIGINS` on Render contains the **exact** frontend origin (e.g., `https://freshwave2026.vercel.app`) with no trailing slash.
- Redeploy the backend after editing environment variables.

## Database Connection Issues (Neon PostgreSQL)
- Confirm `?sslmode=require` is present in `DATABASE_URL`.
- Verify Neon project is active and credentials are correct.
- Ensure Alembic migrations have been run: `alembic upgrade head`.

## Registration Blocked: "CAPACITY_REACHED" or "REGISTRATION_CLOSED"
- Log in as **Admin** → **Event Settings** to check `Registration Enabled` and `Maximum Registrations`.

## "Invalid or Expired Access Token"
- Staff JWT sessions expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 8 hours). Sign in again.
- If an account was deactivated by the Admin, requests are blocked immediately with `403 Forbidden`.

## Lost QR Pass After Registration
- Raw QR tokens are intentionally never stored on the server.
- As **Admin**, go to **Students & Passes**, locate the student, click **Replace**, issue a new pass, and download/print the replacement immediately. The previous pass is automatically revoked.

## Rate Limit (`429 Too Many Requests`)
- Login, QR verification, and manual lookup endpoints are rate-limited to prevent brute-force and roll-number enumeration.
- Wait the number of seconds indicated in the `Retry-After` header, or adjust the `RATE_LIMIT_*` environment variables if your venue runs many checks through one NAT IP.
