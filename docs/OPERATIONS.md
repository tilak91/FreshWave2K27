# Operations Guide — FreshWave 2026

## 1. Account Creation

### Initial Admin Account
Run once from `backend/`:
```bash
python scripts/create_initial_users.py --interactive
```
Choose role `1` (`ADMIN`), enter a strong password (minimum 8 characters), and keep credentials offline.

### Registration Operators (2 Accounts)
1. Log in as **Admin** → open **Staff Accounts** → click **Add Staff Account**.
2. Create `operator1` and `operator2` with role **Registration Operator**.
3. Both operators can register students concurrently from separate laptops. Duplicate roll numbers and capacity limits are enforced atomically by PostgreSQL.

### Gate Staff Accounts
1. Log in as **Admin** → open **Staff Accounts** → click **Add Staff Account**.
2. Create one account per entrance device (e.g., `gate1`, `gate2`) with role **Gate Staff**.
3. If a phone is lost or a volunteer shift ends, **Deactivate** the account immediately — access is revoked on the very next request.

## 2. Digital Pass Issuance & Security

- Immediately after registering a student, the operator sees the portrait **Digital Pass Preview** with **Download PDF** and **Print Pass** buttons.
- **Important**: For security, raw QR tokens are **never stored** in the database (only keyed HMAC-SHA256 hashes). Operators should download or print the pass immediately on the confirmation screen.
- If a student loses their pass later (and has not checked in yet), an **Admin** can open **Students & Passes → Replace** to revoke the old pass and generate a brand-new pass with a new QR token.

## 3. Gate QR Scanning Setup (Android Mobile)

1. Open the Vercel HTTPS URL in **Android Chrome** (camera scanning requires HTTPS).
2. Sign in with a `GATE_STAFF` account.
3. Keep the mode set to **SCAN QR CODE** and grant camera permission when prompted.
4. Point the rear camera at the student's QR pass:
   - **Green — ENTRY APPROVED**: Allow student inside.
   - **Red — ALREADY CHECKED IN**: Show previous check-in timestamp; deny entry.
   - **Red — ENTRY DENIED – PASS REVOKED**: Direct student to Admin desk.
   - **Red — INVALID PASS**: Unrecognized or tampered QR; direct student to Admin desk.

## 4. Manual Entry Verification (Damaged / Unavailable QR)

Use **MANUAL CHECK** when a student arrives with a dead phone, damaged QR code, or missing pass image:

1. Tap **MANUAL CHECK** on the Gate dashboard.
2. Enter the student's **exact roll number** (spacing/hyphens/casing are normalized automatically; partial matches are rejected).
3. Tap **Look Up Student**.
4. Review the student's name, roll number, branch, academic year, Pass ID, and pass status.
5. **Physically inspect the student's valid College ID card** and confirm every detail matches.
6. Check the confirmation checkbox: *"I have physically inspected this student's valid College ID card..."*
7. Tap **Confirm Manual Entry**.
8. The system atomically marks the pass as `USED` (`MANUAL_ROLL_NUMBER`) and displays **ENTRY APPROVED – MANUAL VERIFICATION**.
9. Any later QR scan or manual check for the same pass is automatically rejected. Every lookup and confirmation attempt is permanently logged under **Admin → Entry Logs**.
