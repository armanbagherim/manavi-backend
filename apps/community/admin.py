from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from core.admin import BaseModelAdmin

from .models import (
    Donation,
    DonationCampaign,
    DonationPaymentRequest,
    Event,
    EventPageHero,
    EventTicket,
    EventTicketPaymentRequest,
    GratitudePost,
    GratitudeReaction,
    GratitudeRepost,
    GratitudeReply,
    OnlineSession,
    SessionRegistration,
)


class SessionRegistrationInline(admin.TabularInline):
    model = SessionRegistration
    extra = 0
    readonly_fields = ("user", "status", "created_at")


@admin.register(OnlineSession)
class OnlineSessionAdmin(BaseModelAdmin):
    list_display = ("title", "session_type", "schedule_day", "schedule_time", "capacity", "is_active")
    list_filter = ("session_type", "is_active", "schedule_day")
    search_fields = ("title", "description")
    inlines = [SessionRegistrationInline]


@admin.register(SessionRegistration)
class SessionRegistrationAdmin(BaseModelAdmin):
    list_display = ("user", "session", "status", "attended_at", "created_at")
    list_filter = ("status", "session__session_type")
    search_fields = ("user__username", "user__phone_number", "session__title")
    actions = ["mark_attended", "mark_not_attended"]

    @admin.action(description=_("علامتگذاری حضور"))
    def mark_attended(self, request, queryset):
        queryset.update(attended_at=timezone.now())

    @admin.action(description=_("لغو علامت حضور"))
    def mark_not_attended(self, request, queryset):
        queryset.update(attended_at=None)


@admin.register(GratitudePost)
class GratitudePostAdmin(BaseModelAdmin):
    list_display = (
        "user",
        "text_preview",
        "category",
        "is_anonymous",
        "has_audio",
        "is_approved",
        "is_active",
        "created_at",
        "row_actions",
    )
    list_filter = ("is_approved", "is_active", "category", "is_anonymous")
    search_fields = ("user__username", "user__phone_number", "text", "display_name")
    actions = ["approve_posts", "reject_posts"]

    @admin.display(description=_("متن"))
    def text_preview(self, obj):
        return obj.text[:60] if obj.text else "-"

    @admin.display(description=_("دارای صوت"), boolean=True)
    def has_audio(self, obj):
        return bool(obj.audio)

    @admin.display(description=_("تایید / رد"))
    def row_actions(self, obj):
        approve_url = reverse("admin:community_gratitudepost_approve", args=[obj.pk])
        reject_url = reverse("admin:community_gratitudepost_reject", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" title="{}">{}</a>&nbsp;'
            '<a class="button" href="{}" title="{}">{}</a>',
            approve_url,
            _("تایید این پست"),
            _("تایید"),
            reject_url,
            _("رد این پست"),
            _("رد"),
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:pk>/approve/",
                self.admin_site.admin_view(self.approve_view),
                name="community_gratitudepost_approve",
            ),
            path(
                "<int:pk>/reject/",
                self.admin_site.admin_view(self.reject_view),
                name="community_gratitudepost_reject",
            ),
        ]
        return custom_urls + urls

    def _change_status(self, request, pk, approved):
        obj = get_object_or_404(GratitudePost, pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied

        GratitudePost.objects.filter(pk=pk).update(
            is_approved=approved, is_active=approved
        )
        state = _("تایید شد") if approved else _("رد شد")
        self.message_user(
            request,
            _("پست شکرگزاری شماره {} {}.").format(pk, state),
            messages.SUCCESS,
        )
        return HttpResponseRedirect(
            reverse("admin:community_gratitudepost_changelist")
        )

    def approve_view(self, request, pk):
        return self._change_status(request, pk, True)

    def reject_view(self, request, pk):
        return self._change_status(request, pk, False)

    @admin.action(description=_("تایید پستهای انتخابشده"))
    def approve_posts(self, request, queryset):
        queryset.update(is_approved=True, is_active=True)

    @admin.action(description=_("رد پستهای انتخابشده"))
    def reject_posts(self, request, queryset):
        queryset.update(is_approved=False, is_active=False)


@admin.register(GratitudeReaction)
class GratitudeReactionAdmin(BaseModelAdmin):
    list_display = ("user", "post", "reaction", "created_at")
    list_filter = ("reaction",)
    search_fields = ("user__username", "user__phone_number")


@admin.register(GratitudeRepost)
class GratitudeRepostAdmin(BaseModelAdmin):
    list_display = ("user", "post", "created_at")
    search_fields = ("user__username", "user__phone_number")


@admin.register(GratitudeReply)
class GratitudeReplyAdmin(BaseModelAdmin):
    list_display = ("user", "post", "content_preview", "is_approved", "created_at", "row_actions")
    list_filter = ("is_approved",)
    search_fields = ("user__username", "user__phone_number", "content")
    actions = ["approve_replies", "reject_replies"]

    @admin.display(description=_("متن"))
    def content_preview(self, obj):
        return obj.content[:60] if obj.content else "-"

    @admin.display(description=_("تایید / رد"))
    def row_actions(self, obj):
        approve_url = reverse("admin:community_gratitudereply_approve", args=[obj.pk])
        reject_url = reverse("admin:community_gratitudereply_reject", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" title="{}">{}</a>&nbsp;'
            '<a class="button" href="{}" title="{}">{}</a>',
            approve_url,
            _("تایید این پاسخ"),
            _("تایید"),
            reject_url,
            _("رد این پاسخ"),
            _("رد"),
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:pk>/approve/",
                self.admin_site.admin_view(self.approve_view),
                name="community_gratitudereply_approve",
            ),
            path(
                "<int:pk>/reject/",
                self.admin_site.admin_view(self.reject_view),
                name="community_gratitudereply_reject",
            ),
        ]
        return custom_urls + urls

    def _change_status(self, request, pk, approved):
        obj = get_object_or_404(GratitudeReply, pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied

        GratitudeReply.objects.filter(pk=pk).update(is_approved=approved)
        state = _("تایید شد") if approved else _("رد شد")
        self.message_user(
            request,
            _("پاسخ شماره {} {}.").format(pk, state),
            messages.SUCCESS,
        )
        return HttpResponseRedirect(reverse("admin:community_gratitudereply_changelist"))

    def approve_view(self, request, pk):
        return self._change_status(request, pk, True)

    def reject_view(self, request, pk):
        return self._change_status(request, pk, False)

    @admin.action(description=_("تایید پاسخهای انتخابشده"))
    def approve_replies(self, request, queryset):
        queryset.update(is_approved=True)

    @admin.action(description=_("رد پاسخهای انتخابشده"))
    def reject_replies(self, request, queryset):
        queryset.update(is_approved=False)


@admin.register(DonationCampaign)
class DonationCampaignAdmin(BaseModelAdmin):
    list_display = (
        "name",
        "target_amount",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active",)
    search_fields = ("name", "description")


@admin.register(Donation)
class DonationAdmin(BaseModelAdmin):
    list_display = ("user", "amount", "campaign", "status", "created_at")
    list_filter = ("status", "campaign")
    search_fields = ("user__username", "user__phone_number", "campaign__name")


@admin.register(DonationPaymentRequest)
class DonationPaymentRequestAdmin(BaseModelAdmin):
    list_display = ("id", "user", "donation", "is_accepted")
    list_filter = ("is_accepted",)
    search_fields = ("user__username", "donation__id")


class EventTicketInline(admin.TabularInline):
    model = EventTicket
    extra = 0
    readonly_fields = ("user", "status", "created_at")


@admin.register(EventPageHero)
class EventPageHeroAdmin(BaseModelAdmin):
    list_display = ("title", "is_visible", "created_at")
    list_filter = ("is_visible",)
    search_fields = ("title", "description")
    fields = ("title", "description", "image", "is_visible")


@admin.register(Event)
class EventAdmin(BaseModelAdmin):
    list_display = (
        "image_preview",
        "title",
        "event_type",
        "event_date",
        "price",
        "capacity",
        "seats_enabled",
        "total_seats",
        "available_seats",
        "is_active",
    )
    list_filter = ("event_type", "is_active", "seats_enabled")
    search_fields = ("title", "description")
    inlines = [EventTicketInline]
    fields = (
        "title",
        "description",
        "image",
        "event_type",
        "event_date",
        "end_date",
        "online_url",
        "address",
        "capacity",
        "seats_enabled",
        "total_seats",
        "price",
        "is_active",
    )

    @admin.display(description=_("تصویر"))
    def image_preview(self, obj):
        if not obj.image:
            return "—"
        return format_html(
            '<img src="{}" alt="{}" style="width:72px;height:48px;object-fit:cover;border-radius:6px" />',
            obj.image.url,
            obj.title,
        )

    @admin.display(description=_("صندلیهای موجود"))
    def available_seats(self, obj):
        return obj.available_seats if obj.available_seats is not None else "-"


@admin.register(EventTicket)
class EventTicketAdmin(BaseModelAdmin):
    list_display = (
        "user",
        "event",
        "status",
        "ticket_code",
        "seat_number",
        "is_checked_in",
        "created_at",
        "row_actions",
    )
    list_filter = ("status", "event")
    search_fields = ("user__username", "user__phone_number", "event__title", "ticket_code", "seat_number")
    readonly_fields = ("ticket_code", "qr_image", "checked_in_at")
    actions = ["check_in_selected"]

    @admin.display(description=_("چکاین"), boolean=True)
    def is_checked_in(self, obj):
        return obj.is_checked_in

    @admin.display(description=_("چکاین"))
    def row_actions(self, obj):
        if obj.is_checked_in:
            return _("چکاین شده")
        url = reverse("admin:community_eventticket_check_in", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" title="{}">{}</a>',
            url,
            _("چکاین بلیت"),
            _("چکاین"),
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:pk>/check-in/",
                self.admin_site.admin_view(self.check_in_view),
                name="community_eventticket_check_in",
            ),
        ]
        return custom_urls + urls

    def check_in_view(self, request, pk):
        obj = get_object_or_404(EventTicket, pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied

        if obj.checked_in_at:
            self.message_user(request, _("این بلیت قبلاً چکاین شده است."), messages.WARNING)
        elif obj.status != EventTicket.Status.ACTIVE:
            self.message_user(request, _("فقط بلیتهای فعال قابل چکاین هستند."), messages.ERROR)
        else:
            obj.checked_in_at = timezone.now()
            obj.save(update_fields=["checked_in_at"])
            self.message_user(request, _("بلیت شماره {} چکاین شد.").format(obj.pk), messages.SUCCESS)
        return HttpResponseRedirect(reverse("admin:community_eventticket_changelist"))

    @admin.action(description=_("چکاین بلیتهای انتخابشده"))
    def check_in_selected(self, request, queryset):
        now = timezone.now()
        checked = 0
        for ticket in queryset.filter(status=EventTicket.Status.ACTIVE, checked_in_at__isnull=True):
            ticket.checked_in_at = now
            ticket.save(update_fields=["checked_in_at"])
            checked += 1
        self.message_user(request, _("{} بلیت چکاین شد.").format(checked), messages.SUCCESS)


@admin.register(EventTicketPaymentRequest)
class EventTicketPaymentRequestAdmin(BaseModelAdmin):
    list_display = ("id", "user", "ticket", "is_accepted")
    list_filter = ("is_accepted",)
    search_fields = ("user__username", "ticket__id")
