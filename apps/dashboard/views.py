import json
from collections import defaultdict
from datetime import datetime, timedelta

from django.apps import apps
from django.contrib.auth import get_user_model
from django.core.exceptions import FieldError
from django.db import DatabaseError
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.utils.translation import gettext as _

from apps.community.models import (
    Donation,
    EventTicket,
    GratitudePost,
    SessionRegistration,
)
from apps.payment.choice import TRANSACTION_STATUS_SUCCESSFUL
from apps.payment.models import Transaction, Wallet

User = get_user_model()

# Gregorian month names in Persian, used by the monthly chart labels.
MONTH_LABELS = (
    "ژانویه",
    "فوریه",
    "مارس",
    "آوریل",
    "مه",
    "ژوئن",
    "ژوئیه",
    "اوت",
    "سپتامبر",
    "اکتبر",
    "نوامبر",
    "دسامبر",
)


def _get_model(app_label, model_name):
    """Resolve a model lazily so the dashboard survives models added in parallel."""
    try:
        return apps.get_model(app_label, model_name)
    except LookupError:
        return None


def _safe_count(model, **filters):
    if model is None:
        return 0
    try:
        return model.objects.filter(**filters).count()
    except (FieldError, DatabaseError):
        return 0


def _safe_sum(model, field, **filters):
    if model is None:
        return 0
    try:
        return model.objects.filter(**filters).aggregate(total=Sum(field))["total"] or 0
    except (FieldError, DatabaseError):
        return 0


def _month_buckets(count=6):
    today = timezone.localtime(timezone.now())
    year, month = today.year, today.month
    buckets = []
    for _ in range(count):
        buckets.append((year, month))
        month -= 1
        if month == 0:
            year -= 1
            month = 12
    return list(reversed(buckets))


def _monthly_chart_data():
    """Aggregate successful payments and course enrollments per month."""
    buckets = _month_buckets()
    start = datetime(
        buckets[0][0], buckets[0][1], 1, tzinfo=timezone.get_current_timezone()
    )

    sales = defaultdict(float)
    for row in (
        Transaction.objects.filter(
            status=TRANSACTION_STATUS_SUCCESSFUL, created_at__gte=start
        )
        .annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Sum("amount"))
    ):
        if row["month"]:
            sales[(row["month"].year, row["month"].month)] = float(row["total"] or 0)

    enrollments = defaultdict(int)
    course_track = _get_model("courses", "CourseTrack")
    if course_track is not None:
        for row in (
            course_track.objects.filter(created_at__gte=start)
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(total=Count("id"))
        ):
            if row["month"]:
                enrollments[(row["month"].year, row["month"].month)] = row["total"]

    return {
        "labels": [f"{MONTH_LABELS[month - 1]} {year}" for year, month in buckets],
        "datasets": [
            {
                "label": _("فروش"),
                "type": "line",
                "data": [sales[bucket] for bucket in buckets],
                "backgroundColor": "#20b2aa",
                "borderColor": "#20b2aa",
            },
            {
                "label": _("ثبتنام دورهها"),
                "type": "bar",
                "data": [enrollments[bucket] for bucket in buckets],
                "backgroundColor": "#f59e0b",
                "borderColor": "#f59e0b",
            },
        ],
    }


def dashboard_callback(request, context):
    this_week_users = User.objects.filter(
        date_joined__gte=(timezone.now() - timedelta(days=7)).date()
    ).count()
    last_week_users = (
        User.objects.filter(
            date_joined__lte=(timezone.now() - timedelta(days=7)).date(),
            date_joined__gte=(timezone.now() - timedelta(days=14)).date(),
        ).count()
        or 1
    )
    progress_users = (this_week_users / last_week_users) * 100
    progress_users = round(progress_users, 2)

    # Community stats
    successful_donations = Donation.objects.filter(status="successful")
    total_donations = successful_donations.aggregate(total=Sum("amount"))["total"] or 0
    donations_count = successful_donations.count()
    active_registrations = SessionRegistration.objects.filter(status="active").count()
    active_tickets = EventTicket.objects.filter(status="active").count()
    pending_posts = GratitudePost.objects.filter(is_approved=False, is_active=True).count()

    # New moderation / growth stats
    learning_paths = _safe_count(_get_model("courses", "LearningPath"))
    pending_reviews = _safe_count(_get_model("base", "UserReview"), status="pending")
    gratitude_interactions = sum(
        _safe_count(_get_model("community", model_name))
        for model_name in ("GratitudeReaction", "GratitudeRepost", "GratitudeReply")
    )
    checked_in_tickets = _safe_count(EventTicket, checked_in_at__isnull=False)
    campaign_raised = _safe_sum(
        _get_model("community", "DonationCampaign"), "raised_amount"
    )

    progress_text = _("پیشرفت نسبت به هفته گذشته")

    # Calculate total wallet balance
    wallet_balances = Wallet.objects.all().aggregate(total_balance=Sum("current_balance"))[
        "total_balance"
    ] or 0

    context.update(
        {
            "navigation": [],
            "filters": [],
            "kpi": [
                {
                    "title": _("کاربران ثبتشده"),
                    "metric": this_week_users,
                    "footer": mark_safe(  # noqa: S308
                        f'<strong class="text-green-600 font-medium">+{progress_users}%</strong>&nbsp;{progress_text}'
                    ),
                },
                {"title": _("موجودی کیف پولها"), "metric": f"$ {wallet_balances}"},
                {
                    "title": _("کل حمایتهای مالی"),
                    "metric": f"{donations_count} ({total_donations:,})",
                },
                {"title": _("ثبتنام جلسات"), "metric": active_registrations},
                {"title": _("بلیط رویدادها"), "metric": active_tickets},
                {"title": _("پستهای شکرگزاری در انتظار تایید"), "metric": pending_posts},
                {"title": _("مسیرهای یادگیری"), "metric": learning_paths},
                {"title": _("نظرات کاربران در انتظار تایید"), "metric": pending_reviews},
                {"title": _("تعاملات شکرگزاری"), "metric": gratitude_interactions},
                {
                    "title": _("حضور بلیطها"),
                    "metric": f"{checked_in_tickets} / {active_tickets}",
                },
                {
                    "title": _("مبلغ جمعآوری شده کمپینها"),
                    "metric": f"{campaign_raised:,}",
                },
            ],
            "chart": json.dumps(_monthly_chart_data()),
        }
    )

    return context
