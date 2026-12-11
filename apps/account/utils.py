from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from rest_framework_simplejwt.tokens import RefreshToken

from apps.account.models import User

from .models import NewUserProxy


def get_full_static_url(request: HttpRequest, relative_url: str) -> str:
    # Construct the full static URL
    static_url = static(relative_url)  # e.g., '/static/icons/facebook.png'
    full_url = request.build_absolute_uri(static_url)  # e.g., 'https://website.com/static/icons/facebook.png'
    return full_url


def send_forget_password_mail(request: HttpRequest, email: str, name: str, code: str) -> None:
    template: str = "account/forget_password.template"
    subject: str = _("Lost Your Amozesh-manavi Password? No Worries!")
    context: dict = {
        "name": name,
        "code": code,
        "facebook_icon": get_full_static_url(request, "icons/facebook.png"),
        "instagram_icon": get_full_static_url(request, "icons/instagram.png"),
        "twitter_icon": get_full_static_url(request, "icons/twitter.png"),
        "amozesh_manavi_icon": get_full_static_url(request, "icons/amozesh_manavi.png"),
    }
    html_msg = render_to_string(template, context)

    send_mail(
        subject=subject,
        recipient_list=[email],
        html_message=html_msg,
        message=_("your verification code is :{code}").format(code=code),
        from_email=settings.EMAIL_HOST_USER,
        fail_silently=True,
    )


def send_verify_email_mail(request: HttpRequest, email: str, name: str, code: str) -> None:
    template: str = "account/verify_email.template"
    subject: str = _("Welcome to Amozesh-manavi")
    context: dict = {
        "name": name,
        "code": code,
        "facebook_icon": get_full_static_url(request, "icons/facebook.png"),
        "instagram_icon": get_full_static_url(request, "icons/instagram.png"),
        "twitter_icon": get_full_static_url(request, "icons/twitter.png"),
        "amozesh_manavi_icon": get_full_static_url(request, "icons/amozesh_manavi.png"),
    }
    html_msg = render_to_string(template, context)

    send_mail(
        subject=subject,
        recipient_list=[email],
        html_message=html_msg,
        message=_("your verification code is :{code}").format(code=code),
        from_email=settings.EMAIL_HOST_USER,
        fail_silently=True,
    )


def new_user_badge_callback(request):
    start_time = (timezone.now() - timedelta(days=1)).date()
    return NewUserProxy.objects.filter(date_joined__date__gte=start_time).count()


def process_phone_number(phone_number):
    # Convert Persian numbers to English numbers
    persian_to_english = {"۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4", "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9"}

    # Convert Persian digits to English
    for persian_digit, english_digit in persian_to_english.items():
        phone_number = phone_number.replace(persian_digit, english_digit)

    # Remove leading zero if present
    if phone_number.startswith("0"):
        phone_number = phone_number[1:]

    # Remove +98 prefix if present
    if phone_number.startswith("+98"):
        phone_number = phone_number[3:]

    return phone_number


def generate_tokens(user):
    refresh = RefreshToken.for_user(user)
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }
