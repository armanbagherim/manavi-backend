import io
import secrets

from django.core.files.base import ContentFile


def pending_gratitude_badge_callback(request):
    """Count gratitude posts waiting for approval (shown as a sidebar badge)."""
    from .models import GratitudePost

    return GratitudePost.objects.filter(is_approved=False, is_active=True).count()


def generate_ticket_code():
    """Return a short, hard-to-guess ticket code."""
    return secrets.token_hex(10).upper()


def build_qr_image_file(code):
    """Render a PNG QR code holding the ticket code."""
    import qrcode

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=3,
    )
    qr.add_data(code)
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name=f"{code}.png")
