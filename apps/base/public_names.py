"""Public author labels must never fall back to private account identifiers."""
import re

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_PHONE = re.compile(r"(?<!\d)\d(?:[\s+()./\-\u200b-\u200f\u202a-\u202e]*\d){6,}(?!\d)")


def public_name(value, fallback="کاربر"):
    name = str(value or "").strip()
    normalized = name.translate(_DIGITS)
    if not name or "@" in name or _PHONE.search(normalized):
        return fallback
    return name


def public_user_name(user):
    if not user:
        return "کاربر"
    full_name = " ".join(
        str(part).strip()
        for part in (getattr(user, "first_name", ""), getattr(user, "last_name", ""))
        if part
    ).strip()
    return public_name(full_name)
