from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.shortcuts import redirect
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from tinymce.widgets import TinyMCE

from apps.courses.constant import SystemCategories
from apps.dashboard.admin import StackedInline, TabularInline
from apps.landing.models import (
    AboutUs,
    AppRelease,
    AppReleaseSettings,
    Landing,
    LandingStatistics,
    RadioPost,
    RadioPostAudio,
    RadioStation,
    RadioTrack,
    Slider,
    SliderItem,
    UserReviewPage,
)
from core.admin import BaseModelAdmin


class LandingStatisticsInline(TabularInline):
    model = LandingStatistics
    tab = True
    extra = 0
    fields = ("title", "value")
    verbose_name = _("Statistic")
    verbose_name_plural = _("Statistics")


class LandingAdminForm(forms.ModelForm):
    class Meta:
        model = Landing
        fields = "__all__"

    def clean_podcasts(self):
        podcasts = self.cleaned_data.get("podcasts")
        if podcasts is not None and len(podcasts) > 6:
            raise ValidationError(
                _("You can select at most %(max)d podcasts."),
                params={"max": 6},
            )
        return podcasts


@admin.register(Landing)
class LandingAdmin(BaseModelAdmin):
    form = LandingAdminForm
    inlines = [LandingStatisticsInline]
    list_display = ("banner", "banner_mobile", "created_at")
    list_filter = ("created_at",)
    search_fields = ("banner", "banner_mobile")
    ordering = ("created_at",)
    readonly_fields = [
        "created_at",
        "updated_at",
        "updated_by",
    ]

    fieldsets = (
        (
            _("Homepage content"),
            {
                "fields": (
                    "hero_is_visible",
                    "hero_heading",
                    "hero_subtitle",
                    "hero_description",
                    "hero_audio",
                    "support_is_visible",
                    "support_heading",
                    "support_description",
                    "support_audio",
                    "introduction_text",
                    "hero_primary_label",
                    "hero_primary_url",
                    "hero_secondary_label",
                    "hero_secondary_url",
                    "announcement_is_active",
                    "announcement_message",
                    "announcement_link_label",
                    "announcement_link_url",
                    "announcement_starts_at",
                    "announcement_ends_at",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Hero And Banner Section"),
            {
                "fields": (
                    "banner",
                    "banner_mobile",
                    "hero_image",
                    "hero_image_mobile",
                    "seminars",
                    "seminar_banners",
                    "we_are_with_you_banners",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Courses Section"),
            {
                "fields": ("discussions", "podcasts", "special_courses"),
                "classes": ("tab",),
            },
        ),
        (
            _("Content Relations"),
            {
                "fields": (
                    "reviews",
                    "faqs",
                    "products",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Audit Information"),
            {"fields": ("updated_by", "created_at", "updated_at"), "classes": ("tab",)},
        ),
    )

    filter_horizontal = (
        "reviews",
        "faqs",
        "products",
        "discussions",
        "podcasts",
        "special_courses",
        "seminars",
        "seminar_banners",
        "we_are_with_you_banners",
    )

    def get_queryset(self, request):
        """Get queryset with optimizations and status filtering"""
        qs = (
            super()
            .get_queryset(request)
            .select_related("updated_by")
            .prefetch_related(
                "reviews",
                "faqs",
                "products",
                "discussions",
                "podcasts",
                "special_courses",
                "seminars",
                "seminar_banners",
                "we_are_with_you_banners",
            )
        )
        return qs

    def changelist_view(self, request, extra_context=None):
        """If no Landing exists, go to add form; otherwise go to change form."""
        landing = Landing.objects.first()

        if landing is not None:
            return redirect(reverse("admin:landing_landing_change", args=[landing.id]))

        return redirect(reverse("admin:landing_landing_add"))

    def has_add_permission(self, request):
        """Allow adding only if there is no Landing yet."""
        return not Landing.objects.exists()

    def save_model(self, request, obj, form, change):
        if not getattr(obj, "updated_by_id", None):
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        match db_field.name:
            case "reviews":
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(Q(video__isnull=False) & ~Q(video=""))
                kwargs["required"] = False
            case "podcasts":
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                    category__slug=SystemCategories.podcast.value[1]
                )
            case "special_courses":
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                    category__slug=SystemCategories.special_course.value[1]
                )
            case "discussions":
                kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                    category__slug=SystemCategories.discussion.value[1]
                )

        return super().formfield_for_manytomany(db_field, request, **kwargs)


@admin.register(AboutUs)
class AboutUsAdmin(BaseModelAdmin):
    list_display = ("update_date", "updated_by", "created_at")
    list_filter = ("update_date", "created_at")
    search_fields = ("about", "our_mission")
    ordering = ("-update_date",)
    readonly_fields = [
        "created_at",
        "update_date",
        "updated_by",
    ]
    formfield_overrides = {
        models.TextField: {
            "widget": TinyMCE(
                attrs={"cols": 80, "rows": 30},
            )
        },
    }
    filter_horizontal = ("our_goals",)

    fieldsets = (
        (
            _("Hero Section"),
            {
                "fields": (
                    "hero_image",
                    "hero_image_mobile",
                    "spiritual_goals_image",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Content"),
            {
                "fields": (
                    "journey_start_summary",
                    "about",
                    "about_video",
                    "our_mission",
                    "our_goals",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Audit Information"),
            {
                "fields": (
                    "updated_by",
                    "update_date",
                    "created_at",
                ),
                "classes": ("tab",),
            },
        ),
    )

    def get_queryset(self, request):
        """Get queryset with optimizations and status filtering"""
        qs = super().get_queryset(request).select_related("updated_by").prefetch_related("our_goals")

        # Apply status filter if provided
        status_filter = request.GET.get("status")
        if status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)

        return qs

    def changelist_view(self, request, extra_context=None):
        """If no AboutUs exists, go to add form; otherwise go to change form."""
        about_us = AboutUs.objects.first()

        if about_us is not None:
            return redirect(reverse("admin:landing_aboutus_change", args=[about_us.id]))

        return redirect(reverse("admin:landing_aboutus_add"))

    def has_add_permission(self, request):
        """Allow adding only if there is no AboutUs yet."""
        return not AboutUs.objects.exists()

    def save_model(self, request, obj, form, change):
        if not getattr(obj, "updated_by_id", None):
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(UserReviewPage)
class UserReviewPageAdmin(BaseModelAdmin):
    list_display = ("hero_image", "hero_image_mobile", "created_at")
    list_filter = ("created_at",)
    search_fields = ("hero_image", "hero_image_mobile")
    ordering = ("created_at",)
    readonly_fields = [
        "created_at",
        "update_at",
        "updated_by",
    ]
    fieldsets = (
        (
            _("Hero Section"),
            {
                "fields": (
                    "hero_image",
                    "hero_image_mobile",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Audit Information"),
            {
                "fields": ("updated_by", "created_at", "update_at"),
                "classes": ("tab",),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if not getattr(obj, "updated_by_id", None):
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)

    def get_queryset(self, request):
        """Get queryset with optimizations and status filtering"""
        qs = super().get_queryset(request).select_related("updated_by")
        return qs

    def changelist_view(self, request, extra_context=None):
        """If no UserReviewPage exists, go to add form; otherwise go to change form."""
        user_review_page = UserReviewPage.objects.first()

        if user_review_page is not None:
            return redirect(reverse("admin:landing_userreviewpage_change", args=[user_review_page.id]))

        return redirect(reverse("admin:landing_userreviewpage_add"))

    def has_add_permission(self, request):
        """Allow adding only if there is no AboutUs yet."""
        return not UserReviewPage.objects.exists()


class SliderItemInline(StackedInline):
    model = SliderItem
    tab = True
    extra = 1
    ordering_field = "sort_order"
    hide_ordering_field = True
    fields = (
        "title",
        "description",
        "image",
        "primary_button_text",
        "primary_button_url",
        "secondary_button_text",
        "secondary_button_url",
        "background_color",
        "is_active",
        "sort_order",
        "preview",
    )
    readonly_fields = ("preview",)
    verbose_name = _("Slide")
    verbose_name_plural = _("Slides")

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("sort_order", "id")

    @admin.display(description=_("Preview"))
    def preview(self, obj):
        image_url = ""
        if obj and obj.image:
            try:
                image_url = obj.image.url
            except Exception:
                image_url = ""

        background_color = obj.background_color if obj and obj.background_color else "#FFFFFF"
        title = obj.title if obj else ""
        description = obj.description if obj else ""
        primary_text = obj.primary_button_text if obj else ""
        secondary_text = obj.secondary_button_text if obj else ""

        media_hidden = format_html(" hidden") if not image_url else ""
        media_html = format_html(
            '<div class="slider-item-preview__media"{}><img class="slider-item-preview__image" src="{}" alt=""></div>',
            media_hidden,
            image_url,
        )

        return format_html(
            '<div class="slider-item-preview" data-image-url="{}" style="background-color:{}">'
            "{}"
            '<div class="slider-item-preview__content">'
            '<h4 class="slider-item-preview__title">{}</h4>'
            '<p class="slider-item-preview__description">{}</p>'
            '<div class="slider-item-preview__actions">'
            '<span class="slider-item-preview__button slider-item-preview__button--primary">{}</span>'
            '<span class="slider-item-preview__button slider-item-preview__button--secondary">{}</span>'
            "</div>"
            "</div>"
            "</div>",
            image_url,
            background_color,
            media_html,
            title,
            description,
            primary_text,
            secondary_text,
        )


@admin.register(Slider)
class SliderAdmin(BaseModelAdmin):
    inlines = [SliderItemInline]
    list_display = (
        "name",
        "is_active",
        "auto_play",
        "auto_play_interval",
        "items_count",
        "created_at",
        "updated_at",
    )
    list_filter = ("is_active", "auto_play", "created_at")
    search_fields = ("name",)
    ordering = ("created_at",)
    readonly_fields = ("created_at", "updated_at", "updated_by")

    fieldsets = (
        (
            _("Slider Settings"),
            {
                "fields": (
                    "name",
                    "is_active",
                    "auto_play",
                    "auto_play_interval",
                )
            },
        ),
        (
            _("Audit Information"),
            {
                "fields": ("updated_by", "created_at", "updated_at"),
                "classes": ("tab",),
            },
        ),
    )

    class Media:
        js = (static("dashboard/js/slider_preview.js"),)
        css = {"all": (static("dashboard/css/slider-preview.css"),)}

    def items_count(self, obj):
        return obj.items.count()

    items_count.short_description = _("Slides")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("updated_by").prefetch_related("items")

    def save_model(self, request, obj, form, change):
        if not getattr(obj, "updated_by_id", None):
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)


class RadioTrackInline(StackedInline):
    model = RadioTrack
    tab = True
    extra = 1
    fields = ("title", "audio", "ordering", "is_active")
    verbose_name = _("Radio Track")
    verbose_name_plural = _("Radio Tracks")

    def get_queryset(self, request):
        return super().get_queryset(request).order_by("ordering", "id")


class RadioStationAdmin(BaseModelAdmin):
    inlines = [RadioTrackInline]
    list_display = ("title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title", "description", "stream_url")
    ordering = ("id",)
    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("tracks")


class RadioTrackAdmin(BaseModelAdmin):
    list_display = ("title", "station", "ordering", "is_active", "created_at")
    list_filter = ("is_active", "station")
    search_fields = ("title", "station__title")
    ordering = ("ordering", "id")
    readonly_fields = ("created_at",)


class RadioPostAudioInline(TabularInline):
    model = RadioPostAudio
    extra = 1
    fields = ("title", "audio", "ordering")


@admin.register(RadioPost)
class RadioPostAdmin(BaseModelAdmin):
    inlines = [RadioPostAudioInline]
    list_display = ("title", "is_published", "created_at")
    list_filter = ("is_published",)
    search_fields = ("title", "summary", "content")


class AppReleaseAdminForm(forms.ModelForm):
    changelog = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 5,
                "dir": "rtl",
                "placeholder": "\u06cc\u06a9 \u062a\u063a\u06cc\u06cc\u0631 \u062f\u0631 \u0647\u0631 \u062e\u0637",
            }
        ),
        label="\u062a\u063a\u06cc\u06cc\u0631\u0627\u062a \u0627\u06cc\u0646 \u0646\u0633\u062e\u0647",
        help_text="\u0647\u0631 \u062a\u063a\u06cc\u06cc\u0631 \u0631\u0627 \u062f\u0631 \u06cc\u06a9 \u062e\u0637 \u0628\u0646\u0648\u06cc\u0633\u06cc\u062f. \u062d\u062f\u0627\u06a9\u062b\u0631 30 \u062e\u0637.",
    )

    class Meta:
        model = AppRelease
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and isinstance(self.instance.changelog, list):
            self.initial["changelog"] = "\n".join(self.instance.changelog)

    def clean_changelog(self):
        value = self.cleaned_data.get("changelog", "")
        items = [line.strip() for line in value.splitlines() if line.strip()]
        if len(items) > 30 or any(len(item) > 240 for item in items):
            raise ValidationError(
                "\u062d\u062f\u0627\u06a9\u062b\u0631 30 \u062e\u0637 \u0648 \u0647\u0631 \u062e\u0637 \u062a\u0627 240 \u06a9\u0627\u0631\u0627\u06a9\u062a\u0631 \u0645\u062c\u0627\u0632 \u0627\u0633\u062a."
            )
        return items


@admin.register(AppRelease)
class AppReleaseAdmin(BaseModelAdmin):
    form = AppReleaseAdminForm
    list_display = ("version_name", "version_code", "mandatory", "published", "released_at")
    list_filter = ("published", "mandatory")
    search_fields = ("version_name",)
    ordering = ("-version_code",)
    readonly_fields = ("created_at", "released_at")
    fieldsets = (
        (_("\u0646\u0633\u062e\u0647"), {"fields": ("version_name", "version_code", "changelog")}),
        (
            _("\u0648\u0636\u0639\u06cc\u062a \u0627\u0646\u062a\u0634\u0627\u0631"),
            {"fields": ("mandatory", "published", "released_at")},
        ),
        (
            _(
                "\u0644\u06cc\u0646\u06a9\u200c\u0647\u0627\u06cc \u062f\u0627\u0646\u0644\u0648\u062f \u062a\u0623\u06cc\u06cc\u062f\u200c\u0634\u062f\u0647"
            ),
            {"fields": ("bazaar_url", "myket_url", "direct_url")},
        ),
        (_("\u0633\u0627\u0628\u0642\u0647"), {"fields": ("created_at",)}),
    )


@admin.register(AppReleaseSettings)
class AppReleaseSettingsAdmin(BaseModelAdmin):
    list_display = ("landing_enabled", "updated_at")
    readonly_fields = ("updated_at",)
    fields = ("landing_enabled", "updated_at")

    def has_add_permission(self, request):
        return not AppReleaseSettings.objects.exists() and super().has_add_permission(request)

    def has_delete_permission(self, request, obj=None):
        return False
