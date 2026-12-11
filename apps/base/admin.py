from django import forms
from django.contrib import admin, messages
from django.contrib.admin import SimpleListFilter
from django.core.exceptions import PermissionDenied
from django.db import models
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from tinymce.widgets import TinyMCE

from apps.blog.models import Post
from apps.courses.models import Course
from apps.dashboard.admin import CustomGenericTabularInline
from apps.shop.models import Product
from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter
from core.forms import GenericContentObjectField

from .models import (
    FAQ,
    Banner,
    City,
    Comment,
    CommentLike,
    CommentReply,
    ContactUs,
    Favorite,
    Province,
    Shipping,
    UserReview,
)


class UnreadResponseListFilter(SimpleListFilter):
    title = "Response Status"
    parameter_name = "response_status"

    def lookups(self, request, model_admin):
        return (
            ("unanswered", "Unanswered"),
            ("answered", "Answered"),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "unanswered":
            return queryset.filter(response__isnull=True)
        if value == "answered":
            return queryset.filter(response__isnull=False)
        return queryset


@admin.register(Favorite)
class FavoriteAdmin(BaseModelAdmin):
    list_display = [
        "user",
        "content_type",
        "object_id",
        "content_object_title",
        "is_favorited",
        "created_at",
    ]
    list_filter = ["is_favorited", "content_type", "created_at"]
    search_fields = ["user__email", "user__first_name", "user__last_name"]
    autocomplete_fields = ["user"]
    ordering = ["-created_at"]
    list_editable = ["is_favorited"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (
            _("Favorite Information"),
            {"fields": ("user", "content_type", "object_id", "is_favorited")},
        ),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def content_object_title(self, obj):
        """Display the title of the favorited object."""
        try:
            content_obj = obj.content_object
            if hasattr(content_obj, "title"):
                return content_obj.title
            elif hasattr(content_obj, "name"):
                return content_obj.name
            else:
                return str(content_obj)
        except Exception:
            return f"Object {obj.object_id} (deleted)"

    content_object_title.short_description = _("Content Object")


@admin.register(ContactUs)
class ContactUsAdmin(BaseModelAdmin):
    list_display = (
        "full_name",
        "email",
        "message_preview",
        "responded_at",
        "responded_by",
        "created_at",
    )
    list_filter = ("responded_at", "created_at")
    search_fields = ("full_name", "email", "message")
    autocomplete_fields = ["responded_by"]
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "responded_at")

    fieldsets = (
        (_("Contact Information"), {"fields": ("full_name", "email", "message")}),
        (_("Response"), {"fields": ("response", "responded_by")}),
        (
            _("Timestamps"),
            {"fields": ("created_at", "responded_at"), "classes": ("collapse",)},
        ),
    )

    def message_preview(self, obj):
        return obj.message[:100] + "..." if len(obj.message) > 100 else obj.message

    message_preview.short_description = _("Message Preview")


@admin.register(Province)
class ProvinceAdmin(BaseModelAdmin):
    list_display = ("title", "cities_count", "created_at")
    search_fields = ("title",)
    ordering = ("title",)
    readonly_fields = ("created_at",)

    fieldsets = (
        (_("Basic Information"), {"fields": ("title",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def cities_count(self, obj):
        return obj.cities.count()

    cities_count.short_description = _("Cities Count")


@admin.register(City)
class CityAdmin(BaseModelAdmin):
    list_display = ("title", "province", "created_at")
    list_filter = (("province", PersianAutocompleteSelectFilter), "created_at")
    search_fields = ("title", "province__title")
    autocomplete_fields = ["province"]
    ordering = ("province", "title")
    readonly_fields = ("created_at",)
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "province")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )


class CommentGenericInline(CustomGenericTabularInline):
    model = Comment
    extra = 0
    sortable_options = []
    show_change_link = True
    fields = ("content", "answer", "status")

    def get_formset(self, request, obj=None, **kwargs):
        """Attach request-aware save hooks to set user relations on inline save.

        - On create: set instance.user to the current request.user if empty
        - On first update: set instance.updated_by if it's not set yet
        """
        BaseFormSet = super().get_formset(request, obj, **kwargs)

        class RequestAwareFormSet(BaseFormSet):
            def save_new(self, form, commit=True):
                instance = super().save_new(form, commit=False)
                if not getattr(instance, "user_id", None):
                    instance.user = request.user
                if commit:
                    instance.save()
                return instance

            def save_existing(self, form, instance, commit=True):
                saved_instance = super().save_existing(form, instance, commit=False)
                if not getattr(instance, "updated_by_id", None):
                    instance.updated_by = request.user
                if commit:
                    instance.save()
                return saved_instance

        return RequestAwareFormSet


class CommentAdminForm(forms.ModelForm):
    content_object_selector = forms.CharField(label=_("Related object"), required=True)

    class Meta:
        model = Comment
        fields = [
            "status",
            "content",
            "answer",
            # content_object is represented by content_object_selector
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # IMPORTANT:
        # This field MUST be constructed lazily at runtime (in __init__),
        # not at import time (class body). Otherwise Django will query
        # django_content_type while importing admin modules, which breaks
        # `migrate` on a fresh database before contenttypes migrations run.
        self.fields["content_object_selector"] = GenericContentObjectField(
            label=_("Related object"),
            required=True,
            model_classes=(Course, Post, Product),
            group_by_model=True,
        )

        # Set initial for edit
        if self.instance and self.instance.pk and self.instance.content_type_id and self.instance.object_id:
            ct = self.instance.content_type
            app_model = f"{ct.app_label}.{ct.model}"
            self.fields["content_object_selector"].initial = f"{app_model}:{self.instance.object_id}"

    def save(self, commit=True):
        selector = self.cleaned_data.get("content_object_selector")
        if selector and ":" in selector:
            content_type, object_id = GenericContentObjectField.parse_value(selector)
            self.instance.content_type = content_type
            self.instance.object_id = object_id
        return super().save(commit)


@admin.register(Comment)
class CommentAdmin(BaseModelAdmin):
    form = CommentAdminForm
    list_display = (
        "id",
        "user",
        "status",
        "content_object_admin",
        "created_at",
    )
    list_filter = (
        ("user", PersianAutocompleteSelectFilter),
        "status",
        "content_type",
        "created_at",
    )
    list_filter_submit = True
    search_fields = ("content", "user__email", "user__first_name", "user__last_name", "object_id")
    autocomplete_fields = ["user", "updated_by"]
    readonly_fields = ("user", "updated_by", "created_at", "updated_at")
    ordering = ("-created_at",)
    actions = ["accept_comments"]

    fieldsets = (
        (
            _("Comment"),
            {
                "fields": ("status", "content", "answer", "content_object_selector"),
                "classes": ("tab",),
            },
        ),
        (
            _("Audit information"),
            {
                "fields": ("user", "updated_by", "created_at", "updated_at"),
                "classes": ("tab",),
            },
        ),
    )

    def content_object_admin(self, obj):
        try:
            return str(obj.content_object)
        except Exception:
            return f"Object {obj.object_id} (deleted)"

    content_object_admin.short_description = _("Related Object")

    @admin.action(description=_("Accept selected pending comments"))
    def accept_comments(self, request, queryset):
        updated_count = queryset.filter(status=Comment.Status.PENDING).update(
            status=Comment.Status.APPROVED,
            updated_by=request.user,
        )
        self.message_user(
            request,
            _(f"{updated_count} comment(s) set to 'Approved' by {request.user.username}."),
        )

    def save_model(self, request, obj, form, change) -> None:
        if not change and not obj.user_id:
            obj.user = request.user
        if change and not obj.updated_by_id:
            obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(CommentLike)
class CommentLikeAdmin(BaseModelAdmin):
    list_display = ("user", "comment", "created_at")
    list_filter = ("created_at",)
    search_fields = ("user__email", "user__first_name", "user__last_name", "comment__content")
    autocomplete_fields = ["user"]
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)


@admin.register(CommentReply)
class CommentReplyAdmin(BaseModelAdmin):
    list_display = (
        "id",
        "user",
        "comment",
        "content_preview",
        "is_approved",
        "created_at",
        "row_actions",
    )
    list_filter = ("is_approved", "created_at")
    search_fields = ("content", "user__email", "user__first_name", "user__last_name")
    autocomplete_fields = ["user"]
    readonly_fields = ("user", "created_at", "updated_at")
    ordering = ("-created_at",)
    actions = ["approve_replies", "reject_replies"]

    @admin.display(description=_("Content"))
    def content_preview(self, obj):
        return obj.content[:60] + "..." if len(obj.content) > 60 else obj.content

    @admin.display(description=_("تایید / رد"))
    def row_actions(self, obj):
        approve_url = reverse("admin:base_commentreply_approve", args=[obj.pk])
        reject_url = reverse("admin:base_commentreply_reject", args=[obj.pk])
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
                name="base_commentreply_approve",
            ),
            path(
                "<int:pk>/reject/",
                self.admin_site.admin_view(self.reject_view),
                name="base_commentreply_reject",
            ),
        ]
        return custom_urls + urls

    def _change_status(self, request, pk, approved):
        obj = get_object_or_404(CommentReply, pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied
        CommentReply.objects.filter(pk=pk).update(
            is_approved=approved, updated_by=request.user
        )
        state = _("تایید شد") if approved else _("رد شد")
        self.message_user(
            request,
            _("پاسخ شماره {} {}.").format(pk, state),
            messages.SUCCESS,
        )
        return HttpResponseRedirect(reverse("admin:base_commentreply_changelist"))

    def approve_view(self, request, pk):
        return self._change_status(request, pk, True)

    def reject_view(self, request, pk):
        return self._change_status(request, pk, False)

    @admin.action(description=_("تایید پاسخهای انتخابشده"))
    def approve_replies(self, request, queryset):
        updated = queryset.update(is_approved=True, updated_by=request.user)
        self.message_user(request, _("{} پاسخ تایید شد.").format(updated), messages.SUCCESS)

    @admin.action(description=_("رد پاسخهای انتخابشده"))
    def reject_replies(self, request, queryset):
        updated = queryset.update(is_approved=False, updated_by=request.user)
        self.message_user(request, _("{} پاسخ رد شد.").format(updated), messages.SUCCESS)


@admin.register(Shipping)
class ShippingAdmin(BaseModelAdmin):
    list_display = (
        "title_truncated",
        "sub_title_truncated",
        "price_display",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "created_at")
    search_fields = ("title", "sub_title")
    ordering = ("price", "title")
    list_editable = ("is_active",)
    readonly_fields = ("created_at",)

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "sub_title")}),
        (_("Pricing"), {"fields": ("price",)}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def title_truncated(self, obj):
        """Display truncated title with ellipsis."""
        if obj.title:
            return obj.title[:30] + "..." if len(obj.title) > 30 else obj.title
        return "-"

    title_truncated.short_description = _("Title")
    title_truncated.admin_order_field = "title"

    def sub_title_truncated(self, obj):
        """Display truncated subtitle with ellipsis."""
        if obj.sub_title:
            return obj.sub_title[:30] + "..." if len(obj.sub_title) > 30 else obj.sub_title
        return "-"

    sub_title_truncated.short_description = _("Subtitle")
    sub_title_truncated.admin_order_field = "sub_title"

    def price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #059669; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(5, 150, 105, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(5, 150, 105, 0.2); "
            "box-shadow: 0 1px 3px rgba(5, 150, 105, 0.1);"
            '">{} تومان</span>',
            f"{obj.price:,}",
        )

    price_display.short_description = _("Price")


@admin.register(FAQ)
class FAQAdmin(BaseModelAdmin):
    list_display = ("question_preview", "priority", "is_active", "created_at")
    list_filter = ("is_active", "priority", "created_at")
    search_fields = ("question", "answer")
    ordering = ("-priority", "-created_at")
    list_editable = ("priority", "is_active")
    readonly_fields = ("created_at",)

    fieldsets = (
        (_("FAQ Content"), {"fields": ("question", "answer")}),
        (_("Display Settings"), {"fields": ("priority", "is_active")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def question_preview(self, obj):
        return obj.question[:100] + "..." if len(obj.question) > 100 else obj.question

    question_preview.short_description = _("Question Preview")


@admin.register(UserReview)
class UserReviewAdmin(BaseModelAdmin):
    list_display = ("title", "alias", "status", "created_at", "row_actions")
    list_filter = ("status", "created_at")
    search_fields = ("title", "description", "alias")
    ordering = ("-created_at",)
    save_as_continue = False
    readonly_fields = [
        "created_at",
        "updated_at",
        "uploaded_by",
    ]
    actions = ["approve_reviews", "reject_reviews"]

    fieldsets = (
        (
            _("User Review Info"),
            {
                "fields": ("title", "description", "alias", "image", "video", "voice"),
                "classes": ("tab",),
            },
        ),
        (
            _("Related Content"),
            {
                "fields": ("course", "learning_path"),
                "classes": ("tab",),
            },
        ),
        (
            _("Moderation"),
            {"fields": ("status",), "classes": ("tab",)},
        ),
        (
            _("Audit Information"),
            {
                "classes": ["tab"],
                "fields": ("uploaded_by", "created_at", "updated_at"),
            },
        ),
    )

    @admin.display(description=_("تایید / رد"))
    def row_actions(self, obj):
        approve_url = reverse("admin:base_userreview_approve", args=[obj.pk])
        reject_url = reverse("admin:base_userreview_reject", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" title="{}">{}</a>&nbsp;'
            '<a class="button" href="{}" title="{}">{}</a>',
            approve_url,
            _("تایید این تجربه"),
            _("تایید"),
            reject_url,
            _("رد این تجربه"),
            _("رد"),
        )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<int:pk>/approve/",
                self.admin_site.admin_view(self.approve_view),
                name="base_userreview_approve",
            ),
            path(
                "<int:pk>/reject/",
                self.admin_site.admin_view(self.reject_view),
                name="base_userreview_reject",
            ),
        ]
        return custom_urls + urls

    def _change_status(self, request, pk, value):
        obj = get_object_or_404(UserReview, pk=pk)
        if not self.has_change_permission(request, obj):
            raise PermissionDenied
        UserReview.objects.filter(pk=pk).update(status=value)
        state = _("تایید شد") if value == UserReview.Status.APPROVED else _("رد شد")
        self.message_user(
            request,
            _("تجربه شماره {} {}.").format(pk, state),
            messages.SUCCESS,
        )
        return HttpResponseRedirect(reverse("admin:base_userreview_changelist"))

    def approve_view(self, request, pk):
        return self._change_status(request, pk, UserReview.Status.APPROVED)

    def reject_view(self, request, pk):
        return self._change_status(request, pk, UserReview.Status.REJECTED)

    @admin.action(description=_("تایید تجربههای انتخابشده"))
    def approve_reviews(self, request, queryset):
        updated = queryset.update(status=UserReview.Status.APPROVED)
        self.message_user(request, _("{} تجربه تایید شد.").format(updated), messages.SUCCESS)

    @admin.action(description=_("رد تجربههای انتخابشده"))
    def reject_reviews(self, request, queryset):
        updated = queryset.update(status=UserReview.Status.REJECTED)
        self.message_user(request, _("{} تجربه رد شد.").format(updated), messages.SUCCESS)

    def save_model(self, request, obj, form, change):
        if not obj.uploaded_by:
            obj.uploaded_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(Banner)
class BannerAdmin(BaseModelAdmin):
    list_display = ("__str__", "created_at")
    search_fields = ("url",)
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    formfield_overrides = {
        models.TextField: {
            "widget": TinyMCE(
                attrs={"cols": 80, "rows": 30},
            )
        },
    }

    fieldsets = (
        (_("Media"), {"fields": ("image", "video")}),
        (_("Link"), {"fields": ("url",)}),
        (_("Content"), {"fields": ("content",)}),
        (_("Timestamps"), {"fields": ("created_at",)}),
    )
