from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from app.core.config import settings
from app.models.event_settings import EventSettings
from app.models.pass_model import Pass
from app.models.student import Student

logger = logging.getLogger(__name__)


def send_pass_email(
    *,
    to_email: str,
    student: Student,
    pass_record: Pass,
    pdf_bytes: bytes,
    event_settings: EventSettings,
) -> tuple[bool, str]:
    """Send the generated PDF entry pass via Gmail SMTP.

    Never raises — returns (sent, status_message) so email failures cannot
    roll back or duplicate student registrations/passes.
    """
    if not settings.SMTP_ENABLED:
        return False, "Automatic email delivery is currently disabled."

    if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
        logger.warning("SMTP credentials are missing; skipping email delivery for pass %s", pass_record.pass_id)
        return False, "Email delivery skipped: SMTP credentials are not configured on the server."

    sender_email = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME).strip()
    sender_name = (settings.SMTP_FROM_NAME or event_settings.event_name).strip()
    filename = f"FreshWave2026_{student.normalized_roll_number}_{pass_record.pass_id}.pdf"
    footer_text = (event_settings.branding_settings or {}).get(
        "pass_footer",
        "Valid physical College ID card mandatory for entry. Non-transferable.",
    )

    msg = EmailMessage()
    msg["Subject"] = f"Your {event_settings.event_name} Entry Pass — {pass_record.pass_id}"
    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = to_email

    plain_body = (
        f"Hello {student.full_name},\n\n"
        f"Your registration for {event_settings.event_name} is confirmed!\n\n"
        f"Pass ID: {pass_record.pass_id}\n"
        f"Roll Number: {student.roll_number}\n"
        f"Branch: {student.branch}\n"
        f"Academic Year: {student.academic_year}\n"
        f"Payment Mode: {student.payment_mode}\n"
        f"Date & Time: {event_settings.event_date}\n"
        f"Venue: {event_settings.venue}\n\n"
        f"Your digital entry pass PDF is attached to this email. Please keep it ready at the entrance.\n"
        f"{footer_text}\n\n"
        f"— {event_settings.event_name} Team"
    )
    msg.set_content(plain_body)

    html_body = f"""<!doctype html>
<html>
  <body style="margin:0;padding:24px;background:#05050a;font-family:Arial,Helvetica,sans-serif;color:#e2e8f0;">
    <table width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;margin:0 auto;background:#0f1120;border:1px solid #2b2f55;border-radius:16px;overflow:hidden;">
      <tr>
        <td style="height:6px;background:linear-gradient(90deg,#a855f7,#6366f1,#06b6d4);"></td>
      </tr>
      <tr>
        <td style="padding:28px 28px 18px 28px;">
          <p style="margin:0;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#22d3ee;font-weight:bold;">
            {event_settings.college_name}
          </p>
          <h1 style="margin:8px 0 4px 0;font-size:26px;color:#ffffff;">{event_settings.event_name}</h1>
          <p style="margin:0;font-size:12px;color:#c084fc;letter-spacing:1.2px;text-transform:uppercase;">
            {event_settings.tagline}
          </p>
        </td>
      </tr>
      <tr>
        <td style="padding:0 28px 24px 28px;font-size:14px;line-height:1.6;color:#cbd5e1;">
          <p style="margin:0 0 14px 0;">Hello <strong style="color:#ffffff;">{student.full_name}</strong>,</p>
          <p style="margin:0 0 16px 0;">
            Your registration is confirmed! Your official portrait QR entry pass PDF is attached to this email.
          </p>
          <table width="100%" cellpadding="8" cellspacing="0" style="background:#080a16;border:1px solid #1e223b;border-radius:12px;font-size:13px;">
            <tr>
              <td style="color:#94a3b8;">Pass ID</td>
              <td style="color:#c084fc;font-weight:bold;text-align:right;font-family:monospace;">{pass_record.pass_id}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Roll Number</td>
              <td style="color:#22d3ee;font-weight:bold;text-align:right;font-family:monospace;border-top:1px solid #1e223b;">{student.roll_number}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Branch</td>
              <td style="color:#f8fafc;text-align:right;border-top:1px solid #1e223b;">{student.branch}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Academic Year</td>
              <td style="color:#f8fafc;text-align:right;border-top:1px solid #1e223b;">{student.academic_year}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Payment Mode</td>
              <td style="color:#f8fafc;text-align:right;border-top:1px solid #1e223b;">{student.payment_mode}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Date &amp; Time</td>
              <td style="color:#f8fafc;text-align:right;border-top:1px solid #1e223b;">{event_settings.event_date}</td>
            </tr>
            <tr>
              <td style="color:#94a3b8;border-top:1px solid #1e223b;">Venue</td>
              <td style="color:#f8fafc;text-align:right;border-top:1px solid #1e223b;">{event_settings.venue}</td>
            </tr>
          </table>
          <p style="margin:18px 0 0 0;padding:12px 14px;background:#1a1c30;border-radius:10px;font-size:12px;color:#e2e8f0;">
            <strong>Important:</strong> {footer_text}
          </p>
        </td>
      </tr>
    </table>
  </body>
</html>"""
    msg.add_alternative(html_body, subtype="html")
    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename=filename)

    try:
        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=settings.SMTP_TIMEOUT_SECONDS,
        ) as smtp:
            smtp.ehlo()
            if settings.SMTP_USE_TLS:
                smtp.starttls()
                smtp.ehlo()
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            smtp.send_message(msg)
        return True, f"Entry pass PDF emailed to {to_email}."
    except Exception as exc:
        logger.exception("SMTP pass delivery failed for pass %s: %s", pass_record.pass_id, type(exc).__name__)
        return False, "Registration saved, but email delivery failed. Please download or print the pass manually."

