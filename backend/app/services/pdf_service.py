from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.models.event_settings import EventSettings
from app.models.pass_model import Pass
from app.models.student import Student
from app.services.qr_service import generate_qr_png_bytes

# Portrait digital pass card dimensions (90mm x 155mm — ideal mobile & print badge)
PASS_WIDTH = 105 * mm
PASS_HEIGHT = 175 * mm


def _hex_color(value: str | None, fallback: str) -> colors.Color:
    raw = (value or "").strip()
    if raw.startswith("#") and len(raw) in (4, 7):
        try:
            return colors.HexColor(raw)
        except Exception:
            pass
    return colors.HexColor(fallback)


def generate_pass_pdf_bytes(
    *,
    student: Student,
    pass_record: Pass,
    raw_qr_token: str,
    event_settings: EventSettings,
) -> bytes:
    """Generate a premium portrait-oriented futuristic PDF pass with ReportLab."""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=(PASS_WIDTH, PASS_HEIGHT))
    c.setTitle(f"{event_settings.event_name} - {pass_record.pass_id}")

    branding = event_settings.branding_settings or {}
    purple = _hex_color(branding.get("primary_color"), "#A855F7")
    blue = _hex_color(branding.get("secondary_color"), "#3B82F6")
    cyan = _hex_color(branding.get("accent_color"), "#06B6D4")
    footer_text = branding.get(
        "pass_footer",
        "Valid physical College ID card mandatory for entry. Non-transferable.",
    )

    bg_dark = colors.HexColor("#070812")
    panel_dark = colors.HexColor("#111324")
    border_subtle = colors.HexColor("#262A48")
    text_muted = colors.HexColor("#94A3B8")
    text_light = colors.HexColor("#F8FAFC")

    w, h = PASS_WIDTH, PASS_HEIGHT

    # Dark futuristic background
    c.setFillColor(bg_dark)
    c.rect(0, 0, w, h, stroke=0, fill=1)

    # Subtle ambient corner glow blocks
    c.saveState()
    c.setFillAlpha(0.18)
    c.setFillColor(purple)
    c.circle(0, h, 46 * mm, stroke=0, fill=1)
    c.setFillColor(blue)
    c.circle(w, h - 25 * mm, 42 * mm, stroke=0, fill=1)
    c.setFillColor(cyan)
    c.circle(w * 0.85, 10 * mm, 32 * mm, stroke=0, fill=1)
    c.restoreState()

    # Outer sleek frame
    margin = 4.5 * mm
    c.setStrokeColor(border_subtle)
    c.setLineWidth(1)
    c.roundRect(margin, margin, w - 2 * margin, h - 2 * margin, 4.5 * mm, stroke=1, fill=0)

    # Top neon accent gradient bar (segmented simulation)
    bar_y = h - margin - 2.2 * mm
    bar_w = w - 2 * margin - 6 * mm
    bar_x = margin + 3 * mm
    segments = 40
    seg_w = bar_w / segments
    for i in range(segments):
        t = i / max(1, segments - 1)
        r = purple.red * (1 - t) + cyan.red * t
        g = purple.green * (1 - t) + cyan.green * t
        b = purple.blue * (1 - t) + cyan.blue * t
        c.setFillColor(colors.Color(r, g, b))
        c.rect(bar_x + i * seg_w, bar_y, seg_w + 0.15, 1.8 * mm, stroke=0, fill=1)

    # College name & Event header
    c.setFillColor(cyan)
    c.setFont("Helvetica-Bold", 6.8)
    c.drawCentredString(w / 2, h - 13.5 * mm, event_settings.college_name.upper()[:52])

    c.setFillColor(text_light)
    c.setFont("Helvetica-Bold", 19)
    c.drawCentredString(w / 2, h - 23 * mm, event_settings.event_name.upper()[:24])

    c.setFillColor(purple)
    c.setFont("Helvetica-Bold", 7.2)
    c.drawCentredString(w / 2, h - 28.5 * mm, event_settings.tagline.upper()[:50])

    # Pass category pill
    pill_w = 42 * mm
    pill_h = 6.2 * mm
    pill_x = (w - pill_w) / 2
    pill_y = h - 38.5 * mm
    c.saveState()
    c.setFillAlpha(0.22)
    c.setFillColor(purple)
    c.roundRect(pill_x, pill_y, pill_w, pill_h, 3 * mm, stroke=0, fill=1)
    c.restoreState()
    c.setStrokeColor(purple)
    c.setLineWidth(0.75)
    c.roundRect(pill_x, pill_y, pill_w, pill_h, 3 * mm, stroke=1, fill=0)
    c.setFillColor(colors.HexColor("#E9D5FF"))
    c.setFont("Helvetica-Bold", 7.2)
    c.drawCentredString(w / 2, pill_y + 2.0 * mm, pass_record.category.upper()[:24])

    # Student details panel
    card_x = margin + 4 * mm
    card_w = w - 2 * (margin + 4 * mm)
    card_y = h - 81 * mm
    card_h = 37.5 * mm
    c.setFillColor(panel_dark)
    c.setStrokeColor(border_subtle)
    c.setLineWidth(0.75)
    c.roundRect(card_x, card_y, card_w, card_h, 3 * mm, stroke=1, fill=1)

    # Full name
    c.setFillColor(text_muted)
    c.setFont("Helvetica", 6.2)
    c.drawString(card_x + 4 * mm, card_y + card_h - 5.8 * mm, "ATTENDEE")
    c.setFillColor(text_light)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(card_x + 4 * mm, card_y + card_h - 11.2 * mm, student.full_name[:28])

    # Divider
    c.setStrokeColor(colors.HexColor("#1E223B"))
    c.setLineWidth(0.6)
    c.line(card_x + 4 * mm, card_y + card_h - 14.5 * mm, card_x + card_w - 4 * mm, card_y + card_h - 14.5 * mm)

    # Row 1: Roll Number & Pass ID
    mid_x = card_x + card_w * 0.50
    c.setFillColor(text_muted)
    c.setFont("Helvetica", 5.8)
    c.drawString(card_x + 4 * mm, card_y + 17.5 * mm, "ROLL NUMBER")
    c.drawString(mid_x, card_y + 17.5 * mm, "PASS ID")

    c.setFillColor(cyan)
    c.setFont("Courier-Bold", 8.8)
    c.drawString(card_x + 4 * mm, card_y + 13.0 * mm, student.roll_number[:16])
    c.setFillColor(colors.HexColor("#C084FC"))
    c.drawString(mid_x, card_y + 13.0 * mm, pass_record.pass_id[:16])

    # Row 2: Branch & Academic Year
    c.setFillColor(text_muted)
    c.setFont("Helvetica", 5.8)
    c.drawString(card_x + 4 * mm, card_y + 7.8 * mm, "BRANCH")
    c.drawString(mid_x, card_y + 7.8 * mm, "ACADEMIC YEAR")

    c.setFillColor(text_light)
    c.setFont("Helvetica-Bold", 7.8)
    c.drawString(card_x + 4 * mm, card_y + 3.5 * mm, student.branch[:20])
    c.drawString(mid_x, card_y + 3.5 * mm, student.academic_year[:16])

    # QR Code block (white crisp frame for reliable mobile scanning)
    qr_box_size = 54 * mm
    qr_box_x = (w - qr_box_size) / 2
    qr_box_y = h - 140 * mm
    c.setFillColor(colors.white)
    c.roundRect(qr_box_x, qr_box_y, qr_box_size, qr_box_size, 3 * mm, stroke=0, fill=1)
    c.setStrokeColor(blue)
    c.setLineWidth(1.2)
    c.roundRect(qr_box_x - 1 * mm, qr_box_y - 1 * mm, qr_box_size + 2 * mm, qr_box_size + 2 * mm, 3.5 * mm, stroke=1, fill=0)

    qr_png = generate_qr_png_bytes(raw_qr_token, box_size=12, border=2)
    qr_img = ImageReader(io.BytesIO(qr_png))
    pad = 2.5 * mm
    c.drawImage(
        qr_img,
        qr_box_x + pad,
        qr_box_y + pad,
        width=qr_box_size - 2 * pad,
        height=qr_box_size - 2 * pad,
        preserveAspectRatio=True,
        mask="auto",
    )

    c.setFillColor(text_muted)
    c.setFont("Helvetica-Bold", 6.2)
    c.drawCentredString(w / 2, qr_box_y - 5.2 * mm, "PRESENT AT GATE FOR ONE-TIME QR VERIFICATION")

    # Event Date & Venue row
    meta_y = 20 * mm
    c.setStrokeColor(colors.HexColor("#1E223B"))
    c.setLineWidth(0.6)
    c.setDash(2, 2)
    c.line(card_x, meta_y + 10.5 * mm, card_x + card_w, meta_y + 10.5 * mm)
    c.setDash()

    c.setFillColor(text_muted)
    c.setFont("Helvetica", 5.8)
    c.drawString(card_x, meta_y + 5.8 * mm, "DATE & TIME")
    c.drawRightString(card_x + card_w, meta_y + 5.8 * mm, "VENUE")

    c.setFillColor(text_light)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(card_x, meta_y + 1.5 * mm, event_settings.event_date[:24])
    c.drawRightString(card_x + card_w, meta_y + 1.5 * mm, event_settings.venue[:28])

    # Footer mandate strip
    c.setFillColor(colors.HexColor("#0F1120"))
    c.roundRect(margin + 2 * mm, margin + 2.5 * mm, w - 2 * margin - 4 * mm, 10.5 * mm, 2 * mm, stroke=0, fill=1)
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.setFont("Helvetica-Bold", 5.8)

    # Split footer cleanly across 1 or 2 lines if long
    if len(footer_text) > 58:
        words = footer_text.split()
        line1, line2 = [], []
        for word in words:
            if len(" ".join(line1 + [word])) <= 56:
                line1.append(word)
            else:
                line2.append(word)
        c.drawCentredString(w / 2, margin + 8.6 * mm, " ".join(line1))
        c.drawCentredString(w / 2, margin + 4.9 * mm, " ".join(line2))
    else:
        c.drawCentredString(w / 2, margin + 6.8 * mm, footer_text)

    c.showPage()
    c.save()
    return buffer.getvalue()
