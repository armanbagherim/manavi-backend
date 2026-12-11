from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from tinymce.widgets import TinyMCE

from apps.base.admin import CommentGenericInline
from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .models import Category, Post, Tag


@admin.register(Tag)
class TagAdmin(BaseModelAdmin):
    list_display = ("title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title",)
    ordering = ("title",)
    list_editable = ("is_active",)
    readonly_fields = ("slug", "created_at")

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "slug", "is_active")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )


@admin.register(Category)
class CategoryAdmin(BaseModelAdmin):
    list_display = ("title", "is_active", "created_at")
    list_filter = ("is_active", "created_at")
    search_fields = ("title",)
    # autocomplete_fields = ["parent"]
    ordering = ("title",)
    list_editable = ("is_active",)
    readonly_fields = ("slug", "created_at")

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "slug")}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("parent")

    def parent_display(self, obj):
        if obj.parent:
            return format_html('<span style="color: #6c757d;">{}</span>', obj.parent.title)
        return format_html(
            '<span style="color: #28a745; font-weight: bold;">{}</span>',
            _("Root Category"),
        )

    parent_display.short_description = _("Parent Category")
    parent_display.admin_order_field = "parent"


@admin.register(Post)
class PostAdmin(BaseModelAdmin):
    list_display = [
        "title_truncated",
        "sub_title_truncated",
        "author",
        "category",
        "status_display",
        "tags_display",
        "is_active",
        "created_at",
        "updated_at",
        "published_date",
        "image_preview",
    ]
    list_filter = [
        "is_active",
        ("author", PersianAutocompleteSelectFilter),
        ("category", PersianAutocompleteSelectFilter),
        ("tag_m2m", PersianAutocompleteSelectFilter),
        "created_at",
        "updated_at",
        "published_date",
    ]
    search_fields = [
        "title",
        "sub_title",
        "description",
        "author__username",
        "author__first_name",
        "author__last_name",
        "category__title",
        "tag_m2m__title",
    ]
    autocomplete_fields = ["author", "category"]
    list_editable = ["is_active"]
    readonly_fields = [
        "author",
        "created_at",
        "updated_at",
        "slug",
        "image_preview",
    ]
    filter_horizontal = ("tag_m2m",)
    list_filter_submit = True
    formfield_overrides = {
        models.TextField: {
            "widget": TinyMCE(
                attrs={"cols": 80, "rows": 30},
            )
        },
    }

    fieldsets = (
        (
            _("Basic Information"),
            {
                "fields": (
                    "title",
                    "sub_title",
                    "description",
                    "slug",
                    "author",
                    "category",
                ),
                "classes": ("tab",),
            },
        ),
        (_("Media"), {"fields": ("image", "image_preview"), "classes": ("tab",)}),
        (_("Tags"), {"fields": ("tag_m2m",), "classes": ("tab",)}),
        (
            _("Status"),
            {"fields": ("is_active", "status", "published_date"), "classes": ("tab",)},
        ),
        (_("Comments"), {"fields": [], "classes": ("tab", "CommentGenericInline")}),
        (
            _("Timestamps"),
            {"fields": ("created_at", "updated_at"), "classes": ("tab",)},
        ),
    )

    inlines = [CommentGenericInline]

    def get_queryset(self, request):
        """Get queryset with optimizations and status filtering"""
        qs = super().get_queryset(request).select_related("author", "category").prefetch_related("tag_m2m")

        # Apply status filter if provided
        status_filter = request.GET.get("status")
        if status_filter and status_filter != "all":
            qs = qs.filter(status=status_filter)

        return qs

    def get_list_filter(self, request):
        """Override to add status-based filtering"""
        list_filter = list(super().get_list_filter(request))
        # Remove status from list_filter since we'll handle it with custom tabs
        if "status" in list_filter:
            list_filter.remove("status")
        return list_filter

    def changelist_view(self, request, extra_context=None):
        """Add status tabs to the changelist view"""
        response = super().changelist_view(request, extra_context=extra_context)

        try:
            qs = response.context_data["cl"].queryset
        except (AttributeError, KeyError):
            return response

        # Get the base queryset (without status filtering) for accurate counts
        base_qs = super().get_queryset(request).select_related("author", "category").prefetch_related("tag_m2m")

        # Get status counts for tabs (using base queryset for accurate counts)
        status_counts = {}
        for status_choice in Post.PostStatus.choices:
            status_value = status_choice[0]
            status_label = status_choice[1]
            count = base_qs.filter(status=status_value).count()
            status_counts[status_value] = {
                "label": status_label,
                "count": count,
                "url": f"?status={status_value}",
            }

        # Add "All" tab
        all_count = base_qs.count()
        status_counts["all"] = {"label": _("All Posts"), "count": all_count, "url": "?"}

        # Get current status filter
        current_status = request.GET.get("status", "all")

        # Add tabs to context
        if extra_context is None:
            extra_context = {}
        extra_context.update(
            {
                "status_tabs": status_counts,
                "current_status": current_status,
            }
        )

        response.context_data.update(extra_context)
        return response

    def save_model(self, request, obj, form, change):
        if not change:  # Only set author when creating a new post
            obj.author = request.user
        super().save_model(request, obj, form, change)

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        if obj is None:  # Creating a new post  # noqa: SIM102
            # Remove author field from the form since it will be set automatically
            if "author" in form.base_fields:
                del form.base_fields["author"]
        return form

    def status_display(self, obj):
        # Enhanced colors that work well in both light and dark modes
        status_colors = {
            "draft": "#f59e0b",  # Draft - Amber
            "published": "#10b981",  # Published - Emerald
            "archive": "#6b7280",  # Archive - Gray
        }
        color = status_colors.get(obj.status, "#6b7280")

        # Enhanced styling with better gradients and shadows
        return format_html(
            '<span style="'
            "background: linear-gradient(135deg, {} 0%, {} 100%); "
            "color: white; "
            "padding: 4px 12px; "
            "border-radius: 20px; "
            "font-size: 11px; "
            "font-weight: 600; "
            "box-shadow: 0 2px 8px rgba(0,0,0,0.15); "
            "text-shadow: 0 1px 2px rgba(0,0,0,0.2); "
            "display: inline-block; "
            "min-width: 80px; "
            "text-align: center; "
            "border: 1px solid rgba(255,255,255,0.2); "
            "backdrop-filter: blur(4px); "
            "transition: all 0.2s ease; "
            "cursor: default;"
            '">{}</span>',
            color,
            color,
            obj.get_status_display(),
        )

    status_display.short_description = _("Status")

    def tags_display(self, obj):
        tags = obj.tag_m2m.all()
        if tags:
            # Use vibrant colors that work well in both light and dark modes
            colors = [
                "#007bff",  # Blue
                "#28a745",  # Green
                "#dc3545",  # Red
                "#ffc107",  # Yellow
                "#6f42c1",  # Purple
                "#fd7e14",  # Orange
                "#20c997",  # Teal
                "#e83e8c",  # Pink
            ]

            tag_list = []
            for i, tag in enumerate(tags[:3]):
                color = colors[i % len(colors)]
                tag_list.append(
                    f'<span style="background-color: {color}; color: white; padding: 2px 6px; border-radius: 3px; margin: 1px; font-size: 11px; font-weight: 500; box-shadow: 0 1px 3px rgba(0,0,0,0.2); text-shadow: 0 1px 1px rgba(0,0,0,0.3);">{tag.title}</span>'
                )

            if len(tags) > 3:
                tag_list.append(f'<span style="color: #6c757d; font-size: 11px;">+{len(tags) - 3} more</span>')
            return format_html(" ".join(tag_list))
        return format_html('<span style="color: #6c757d;">{}</span>', _("No Tags"))

    tags_display.short_description = _("Tags")

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 80px; height: 60px; object-fit: cover; border-radius: 8px; border: 2px solid #e5e7eb; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />',
                obj.image.url,
            )
        return format_html('<span style="color: #6c757d;">{}</span>', _("No Image"))

    image_preview.short_description = _("Image Preview")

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
