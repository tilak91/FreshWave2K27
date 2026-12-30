from __future__ import annotations

import io

import qrcode
from qrcode.constants import ERROR_CORRECT_H


def generate_qr_png_bytes(token: str, *, box_size: int = 10, border: int = 3) -> bytes:
    """Render a high-contrast black-on-white QR code image for the opaque token."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(token)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#05050A", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
