import nested_admin
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from tinymce.widgets import TinyMCE
from unfold.contrib.filters.admin import RangeNumericFilter

from apps.base.admin import CommentGenericInline
from apps.dashboard.admin import CustomNestedTabularInline, TabularInline
from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .models import (
    FAQ,
    Category,
    Chapter,
    ChapterTrack,
    Course,
    CourseTrack,
    Discount,
    Episode,
    EpisodeTrack,
    FavoriteCourse,
    LearningPath,
)


# File type validation
def validate_episode_file(file):
    """Validate that episode files are only document, video, or audio formats."""
    if not file:
        return

    filename = file.name.lower()

    # Video formats
    video_extensions = [".mp4", ".avi", ".mov", ".mkv", ".webm", ".flv", ".wmv", ".m4v"]
    # Audio formats
    audio_extensions = [".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".wma"]
    # Document formats
    document_extensions = [
        ".pdf",
        ".doc",
        ".docx",
        ".ppt",
        ".pptx",
        ".xls",
        ".xlsx",
        ".txt",
        ".rtf",
    ]

    allowed_extensions = video_extensions + audio_extensions + document_extensions

    if not any(filename.endswith(ext) for ext in allowed_extensions):
        raise ValidationError(
            _(
                "Only document, video, and audio files are allowed. "
                "Supported formats: PDF, DOC, DOCX, PPT, PPTX, XLS, XLSX, TXT, RTF, "
                "MP4, AVI, MOV, MKV, WEBM, FLV, WMV, M4V, "
                "MP3, WAV, OGG, M4A, AAC, FLAC, WMA"
            )
        )


class EpisodeInline(CustomNestedTabularInline):
    model = Episode
    extra = 1
    hide_title = True
    fields = [
        "title",
        "file",
        "priority",
        "estimated_time",
        "duration_seconds",
        "is_downloadable",
        "is_active",
    ]
    readonly_fields = ["slug"]

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        labels = {
            "title": "عنوان قسمت",
            "file": "فایل رسانه",
            "priority": "ترتیب",
            "estimated_time": "زمان تخمینی (دقیقه)",
            "duration_seconds": "مدت واقعی (ثانیه)",
            "is_downloadable": "قابل دانلود",
            "is_active": "وضعیت انتشار",
        }
        if db_field.name in labels:
            kwargs["label"] = labels[db_field.name]
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def get_extra(self, request, obj=None, **kwargs):
        if obj:
            return 0
        return 1

    def clean(self, value):
        """Validate file type in inline form."""
        cleaned_data = super().clean(value)
        if "file" in cleaned_data and cleaned_data["file"]:
            validate_episode_file(cleaned_data["file"])
        return cleaned_data


class ChapterInline(CustomNestedTabularInline):
    model = Chapter
    sortable_options = []
    extra = 1
    hide_title = True
    fields = ["title", "priority", "total_time_display", "episodes_count_display"]
    readonly_fields = ["total_time_display", "episodes_count_display"]
    inlines = [EpisodeInline]
    tab = True  # Add this to make it appear in tabs

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == "title":
            kwargs["label"] = "عنوان فصل"
        elif db_field.name == "priority":
            kwargs["label"] = "ترتیب فصل"
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def total_time_display(self, obj):
        if obj.pk:
            hours, minutes = divmod(obj.total_time, 60)
            return f"{hours} ساعت و {minutes} دقیقه" if hours else f"{minutes} دقیقه"
        return "۰ دقیقه"

    total_time_display.short_description = _("Total Time")

    def episodes_count_display(self, obj):
        if obj.pk:
            count = obj.episodes.count()
            return f"{count} قسمت"
        return "۰ قسمت"

    episodes_count_display.short_description = _("Episodes Count")

    def get_extra(self, request, obj=None, **kwargs):
        """Show more episode fields in the chapter inline."""
        if obj:
            return 0
        return 1


class DiscountInline(TabularInline):
    sortable_options = []
    model = Discount
    extra = 1
    fields = ["discount_type", "discount_amount", "is_active"]
    tab = True  # Add this to make it appear in tabs

    def get_extra(self, request, obj=None, **kwargs):
        """Show more episode fields in the chapter inline."""
        if obj:
            return 0
        return 1


class FAQInline(TabularInline):
    sortable_options = []
    model = FAQ
    extra = 1
    fields = ["question", "answer", "is_active"]
    tab = True  # Add this to make it appear in tabs

    def get_extra(self, request, obj=None, **kwargs):
        """Show more episode fields in the chapter inline."""
        if obj:
            return 0
        return 1


# Create a custom admin class that properly inherits from both nested_admin and BaseModelAdmin
class NestedCourseAdmin(nested_admin.NestedModelAdmin, BaseModelAdmin):
    pass


@admin.register(Course)
class CourseAdmin(NestedCourseAdmin):
    list_display = [
        "title_truncated",
        "sub_title_truncated",
        "author",
        "category",
        "type_display",
        "status_display",
        "level_display",
        "price_display",
        "final_price_display",
        "has_discount_display",
        "total_time_display",
        "total_chapters_display",
        "total_episodes_display",
        "is_active",
        "created_at",
        "image_preview",
    ]
    list_filter = [
        "is_active",
        ("price", RangeNumericFilter),
        ("author", PersianAutocompleteSelectFilter),
        ("category", PersianAutocompleteSelectFilter),
        "type",
        "status",
        "level",
        "created_at",
        "updated_at",
    ]
    search_fields = [
        "title",
        "sub_title",
        "description",
        "author__username",
        "author__first_name",
        "author__last_name",
        "category__title",
    ]
    autocomplete_fields = ["author", "category"]
    list_editable = ["is_active"]
    readonly_fields = [
        "created_at",
        "updated_at",
        "slug",
        "image_preview",
        "final_price_display",
        "has_discount_display",
        "total_time_display",
        "total_chapters_display",
        "total_episodes_display",
    ]
    inlines = [ChapterInline, DiscountInline, FAQInline, CommentGenericInline]
    list_filter_submit = True

    fieldsets = (
        (
            _("Course Information"),
            {
                "fields": (
                    "title",
                    "sub_title",
                    "description",
                    "description_visible",
                    "slug",
                    "type",
                    "status",
                    "level",
                    "author",
                    "category",
                    "is_active",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Learning Content"),
            {
                "fields": (
                    "goals",
                    "syllabus",
                    "schedule_text",
                    "rich_content",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Media & Pricing"),
            {
                "fields": (
                    "image",
                    "image_preview",
                    "price",
                    "final_price_display",
                    "has_discount_display",
                    "prologue_text",
                    "prologue_file",
                    "prologue_file_name",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Course Details"),
            {
                "fields": (
                    "duration_minutes",
                    "sessions_count",
                    "presenting_text",
                    "presenting_url",
                ),
                "classes": ("tab",),
            },
        ),
        (
            _("Statistics"),
            {
                "fields": (
                    "total_time_display",
                    "total_chapters_display",
                    "total_episodes_display",
                ),
                "classes": ("tab",),
            },
        ),
        (_("Comments"), {"fields": [], "classes": ("tab", "CommentGenericInline")}),
        (
            _("Timestamps"),
            {"fields": ("created_at", "updated_at"), "classes": ("tab",)},
        ),
    )

    formfield_overrides = {
        models.TextField: {
            "widget": TinyMCE(
                attrs={"cols": 80, "rows": 30},
            )
        },
    }

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("author", "category").prefetch_related("discounts")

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

    def type_display(self, obj):
        if obj.type == Course.CourseType.ONLINE:
            return format_html(
                '<span style="background-color: #17a2b8; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Online"),
            )
        else:
            return format_html(
                '<span style="background-color: #6f42c1; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("In Person"),
            )

    type_display.short_description = _("Type")
    type_display.admin_order_field = "type"

    def status_display(self, obj):
        if obj.status == Course.CourseStatus.ONGOING:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Ongoing"),
            )
        elif obj.status == Course.CourseStatus.FINISHED:
            return format_html(
                '<span style="background-color: #6c757d; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Finished"),
            )
        else:  # UPCOMING
            return format_html(
                '<span style="background-color: #ffc107; color: #212529; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Upcoming"),
            )

    status_display.short_description = _("Status")
    status_display.admin_order_field = "status"

    def level_display(self, obj):
        if not obj.level:
            return format_html('<span style="color: #6c757d;">{}</span>', _("Not Set"))
        if obj.level == Course.CourseLevel.BEGINNER:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Beginner"),
            )
        elif obj.level == Course.CourseLevel.INTERMEDIATE:
            return format_html(
                '<span style="background-color: #ffc107; color: #212529; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Intermediate"),
            )
        else:  # ADVANCED
            return format_html(
                '<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Advanced"),
            )

    level_display.short_description = _("Level")
    level_display.admin_order_field = "level"

    def total_time_display(self, obj):
        if obj.pk:
            hours, minutes = divmod(obj.total_time, 60)
            return f"{hours} ساعت و {minutes} دقیقه" if hours else f"{minutes} دقیقه"
        return "۰ دقیقه"

    total_time_display.short_description = _("Total Time")

    def total_chapters_display(self, obj):
        if obj.pk:
            return obj.total_chapters_count
        return 0

    total_chapters_display.short_description = _("Chapters Count")

    def total_episodes_display(self, obj):
        if obj.pk:
            return obj.total_episodes_count
        return 0

    total_episodes_display.short_description = _("Episodes Count")

    def final_price_display(self, obj):
        try:
            if obj.price is None:
                return format_html('<span style="color: #6c757d;">{}</span>', _("Not Set"))

            if obj.is_free:
                return format_html(
                    '<span style="color: #28a745; font-weight: bold;">{}</span>',
                    _("Free"),
                )

            if obj.has_discount:
                final_price = obj.final_price
                if final_price is None:
                    return format_html('<span style="color: #6c757d;">{}</span>', _("Not Set"))
                if final_price == 0:
                    return format_html(
                        '<span style="color: #28a745; font-weight: bold;">{}</span>',
                        _("Free"),
                    )
                else:
                    formatted_price = f"{obj.price:,}"
                    formatted_final_price = f"{final_price:,}"
                    return format_html(
                        '<span style="color: #dc3545; font-weight: bold; text-decoration: line-through;">{} {}</span> → <span style="color: #28a745; font-weight: bold;">{} {}</span>',
                        formatted_price,
                        _("Toman"),
                        formatted_final_price,
                        _("Toman"),
                    )
            else:
                formatted_price = f"{obj.price:,}"
                return format_html(
                    '<span style="color: #007bff; font-weight: bold;">{} {}</span>',
                    formatted_price,
                    _("Toman"),
                )
        except Exception:
            # Fallback if there's any issue with the calculation
            if obj.price is None:
                return format_html('<span style="color: #6c757d;">{}</span>', _("Not Set"))
            formatted_price = f"{obj.price:,}"
            return format_html(
                '<span style="color: #007bff; font-weight: bold;">{} {}</span>',
                formatted_price,
                _("Toman"),
            )

    final_price_display.short_description = _("Final Price")
    final_price_display.admin_order_field = "price"

    def has_discount_display(self, obj):
        try:
            if obj.has_discount:
                discount = obj.active_discount
                if discount and discount.discount_type == Discount.DiscountType.PERCENT:
                    return format_html(
                        '<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}% {}</span>',
                        discount.discount_amount,
                        _("Discount"),
                    )
                elif discount:
                    formatted_amount = f"{discount.discount_amount:,}"
                    return format_html(
                        '<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{} {}</span>',
                        formatted_amount,
                        _("Toman Discount"),
                    )
            return format_html('<span style="color: #6c757d;">{}</span>', _("No Discount"))
        except Exception:
            return format_html('<span style="color: #6c757d;">{}</span>', _("No Discount"))

    has_discount_display.short_description = _("Discount Status")

    def is_free_display(self, obj):
        if obj.is_free:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">✓ {}</span>',
                _("Free"),
            )
        return format_html('<span style="color: #6c757d;">○ {}</span>', _("Paid"))

    is_free_display.short_description = _("Free Course")
    is_free_display.admin_order_field = "price"

    def price_display(self, obj):
        if obj.price is None:
            return format_html('<span style="color: #6c757d;">{}</span>', _("Not Set"))
        if obj.price == 0:
            return format_html('<span style="color: #28a745; font-weight: bold;">{}</span>', _("Free"))
        else:
            formatted_price = f"{obj.price:,}"
            return format_html(
                '<span style="color: #007bff; font-weight: bold;">{} {}</span>',
                formatted_price,
                _("Toman"),
            )

    price_display.short_description = _("Original Price")
    price_display.admin_order_field = "price"

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 80px; height: 60px; object-fit: cover; border-radius: 8px; border: 2px solid #e5e7eb; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />',
                obj.image.url,
            )
        return format_html('<span style="color: #6c757d;">{}</span>', _("No Image"))

    image_preview.short_description = _("Image Preview")


@admin.register(LearningPath)
class LearningPathAdmin(BaseModelAdmin):
    list_display = ["name", "slug", "course_count", "ordering", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["name", "slug", "description"]
    list_editable = ["ordering", "is_active"]
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ["courses"]
    readonly_fields = ["created_at", "course_count"]

    fieldsets = (
        (_("Basic Information"), {"fields": ("name", "slug", "description", "image")}),
        (_("Courses"), {"fields": ("courses", "course_count")}),
        (_("Display Settings"), {"fields": ("ordering", "is_active")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_readonly_fields(self, request, obj=None):
        # BaseModelAdmin makes slugs read-only; keep it editable so prepopulation works.
        return [
            field
            for field in super().get_readonly_fields(request, obj)
            if field not in ("slug", "slug_display")
        ]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related("courses")

    def course_count(self, obj):
        return obj.courses.count()

    course_count.short_description = _("Courses Count")


@admin.register(Chapter)
class ChapterAdmin(BaseModelAdmin):
    list_display = [
        "title",
        "course",
        "priority",
        "episodes_count",
        "total_time_display",
        "created_at",
    ]
    list_filter = ["course", ("priority", RangeNumericFilter), "created_at"]
    search_fields = ["title", "course__title"]
    list_editable = ["priority"]
    readonly_fields = ["created_at", "episodes_count", "total_time_display"]
    inlines = [EpisodeInline]

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "priority")}),
        (_("Course"), {"fields": ("course",)}),
        (_("Statistics"), {"fields": ("episodes_count", "total_time_display")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("course")

    def episodes_count(self, obj):
        count = obj.episodes.count()
        return f"{count} {_('episodes')}"

    episodes_count.short_description = _("Episodes Count")

    def total_time_display(self, obj):
        if obj.pk:
            return f"{obj.total_time} {_('minutes')}"
        return f"0 {_('minutes')}"

    total_time_display.short_description = _("Total Time")


@admin.register(Episode)
class EpisodeAdmin(BaseModelAdmin):
    list_display = [
        "title",
        "chapter",
        "course",
        "file_type",
        "priority",
        "estimated_time",
        "duration_seconds",
        "is_downloadable",
        "is_active",
        "created_at",
    ]
    list_filter = [
        "is_active",
        ("priority", RangeNumericFilter),
        ("estimated_time", RangeNumericFilter),
        "chapter",
        "chapter__course",
        "created_at",
    ]
    search_fields = ["title", "chapter__title", "chapter__course__title"]
    list_editable = [
        "is_active",
        "priority",
        "estimated_time",
        "duration_seconds",
        "is_downloadable",
    ]
    readonly_fields = ["created_at", "slug", "file_preview", "file_type_display"]

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "slug")}),
        (
            _("Chapter & File"),
            {"fields": ("chapter", "file", "file_type_display", "file_preview")},
        ),
        (
            _("Settings"),
            {
                "fields": (
                    "priority",
                    "estimated_time",
                    "duration_seconds",
                    "is_downloadable",
                    "is_active",
                )
            },
        ),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("chapter", "chapter__course")

    def course(self, obj):
        return obj.chapter.course.title

    course.short_description = _("Course")

    def file_type(self, obj):
        """Display file type with color coding."""
        if not obj.file:
            return format_html('<span style="color: #6c757d;">{}</span>', _("No File"))

        file_extension = obj.file.name.split(".")[-1].lower()

        # Video formats
        video_extensions = ["mp4", "avi", "mov", "mkv", "webm", "flv", "wmv", "m4v"]
        # Audio formats
        audio_extensions = ["mp3", "wav", "ogg", "m4a", "aac", "flac", "wma"]
        # Document formats
        document_extensions = [
            "pdf",
            "doc",
            "docx",
            "ppt",
            "pptx",
            "xls",
            "xlsx",
            "txt",
            "rtf",
        ]

        if file_extension in video_extensions:
            return format_html(
                '<span style="background-color: #dc3545; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">🎥 {}</span>',
                file_extension.upper(),
            )
        elif file_extension in audio_extensions:
            return format_html(
                '<span style="background-color: #28a745; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">🎵 {}</span>',
                file_extension.upper(),
            )
        elif file_extension in document_extensions:
            return format_html(
                '<span style="background-color: #007bff; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">📄 {}</span>',
                file_extension.upper(),
            )
        else:
            return format_html(
                '<span style="background-color: #6c757d; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">❓ {}</span>',
                file_extension.upper(),
            )

    file_type.short_description = _("File Type")
    file_type.admin_order_field = "file"

    def file_type_display(self, obj):
        """Display file type in detail view."""
        return self.file_type(obj)

    file_type_display.short_description = _("File Type")

    def file_preview(self, obj):
        """Enhanced file preview with better formatting."""
        if not obj.file:
            return format_html('<span style="color: #6c757d;">{}</span>', _("No File"))

        file_extension = obj.file.name.split(".")[-1].lower()
        filename = obj.file.name.split("/")[-1]

        # Video formats
        video_extensions = ["mp4", "avi", "mov", "mkv", "webm", "flv", "wmv", "m4v"]
        # Audio formats
        audio_extensions = ["mp3", "wav", "ogg", "m4a", "aac", "flac", "wma"]
        # Document formats
        document_extensions = [
            "pdf",
            "doc",
            "docx",
            "ppt",
            "pptx",
            "xls",
            "xlsx",
            "txt",
            "rtf",
        ]

        if file_extension in video_extensions:
            return format_html(
                '<div style="margin: 10px 0;">'
                '<p style="margin-bottom: 5px; font-weight: bold; color: #dc3545;">🎥 Video File</p>'
                '<video controls style="max-width: 400px; max-height: 250px; border-radius: 5px;">'
                '<source src="{}" type="video/{}">'
                "</video>"
                '<p style="margin-top: 5px; font-size: 12px; color: #6c757d;">{}</p>'
                "</div>",
                obj.file.url,
                file_extension,
                filename,
            )
        elif file_extension in audio_extensions:
            return format_html(
                '<div style="margin: 10px 0;">'
                '<p style="margin-bottom: 5px; font-weight: bold; color: #28a745;">🎵 Audio File</p>'
                '<audio controls style="max-width: 400px;">'
                '<source src="{}" type="audio/{}">'
                "</audio>"
                '<p style="margin-top: 5px; font-size: 12px; color: #6c757d;">{}</p>'
                "</div>",
                obj.file.url,
                file_extension,
                filename,
            )
        elif file_extension in document_extensions:
            icon_map = {
                "pdf": "📕",
                "doc": "📘",
                "docx": "📘",
                "ppt": "📙",
                "pptx": "📙",
                "xls": "📗",
                "xlsx": "📗",
                "txt": "📄",
                "rtf": "📄",
            }
            icon = icon_map.get(file_extension, "📄")
            return format_html(
                '<div style="margin: 10px 0;">'
                '<p style="margin-bottom: 5px; font-weight: bold; color: #007bff;">{} Document File</p>'
                '<a href="{}" target="_blank" style="display: inline-block; padding: 8px 16px; '
                'background-color: #007bff; color: white; text-decoration: none; border-radius: 4px;">'
                "📖 View Document</a>"
                '<p style="margin-top: 5px; font-size: 12px; color: #6c757d;">{}</p>'
                "</div>",
                icon,
                obj.file.url,
                filename,
            )
        else:
            return format_html(
                '<div style="margin: 10px 0;">'
                '<p style="margin-bottom: 5px; font-weight: bold; color: #6c757d;">❓ Unknown File Type</p>'
                '<a href="{}" target="_blank" style="color: #6c757d; text-decoration: none;">📁 {}</a>'
                "</div>",
                obj.file.url,
                filename,
            )

    file_preview.short_description = _("File Preview")

    def save_model(self, request, obj, form, change):
        """Validate file type before saving."""
        if obj.file:
            validate_episode_file(obj.file)
        super().save_model(request, obj, form, change)

    def clean(self, value):
        """Validate file type in form."""
        cleaned_data = super().clean(value)
        if "file" in cleaned_data and cleaned_data["file"]:
            validate_episode_file(cleaned_data["file"])
        return cleaned_data


@admin.register(Discount)
class DiscountAdmin(BaseModelAdmin):
    list_display = [
        "course",
        "discount_type",
        "discount_amount_display",
        "is_active",
        "created_at",
    ]
    list_filter = ["is_active", "discount_type", "course", "created_at"]
    search_fields = ["course__title", "course__sub_title"]
    list_editable = ["is_active"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (
            _("Discount Information"),
            {"fields": ("course", "discount_type", "discount_amount")},
        ),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("course")

    def discount_amount_display(self, obj):
        if obj.discount_type == Discount.DiscountType.PERCENT:
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">{}%</span>',
                obj.discount_amount,
            )
        else:
            formatted_amount = f"{obj.discount_amount:,}"
            return format_html(
                '<span style="color: #dc3545; font-weight: bold;">{} تومان</span>',
                formatted_amount,
            )

    discount_amount_display.short_description = _("Discount Amount")
    discount_amount_display.admin_order_field = "discount_amount"


@admin.register(Category)
class CategoryAdmin(BaseModelAdmin):
    list_display = ["title", "is_active", "created_at"]
    list_filter = ["is_active", "created_at"]
    search_fields = ["title"]
    list_editable = ["is_active"]
    readonly_fields = ["created_at", "slug"]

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


@admin.register(EpisodeTrack)
class EpisodeTrackAdmin(BaseModelAdmin):
    list_display = ["user", "episode", "chapter", "course", "is_watch", "created_at"]
    list_filter = [
        "is_watch",
        "episode__chapter",
        "episode__chapter__course",
        "created_at",
    ]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "episode__title",
    ]
    list_editable = ["is_watch"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (_("Tracking Information"), {"fields": ("user", "episode")}),
        (_("Watch Status"), {"fields": ("is_watch",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "episode", "episode__chapter", "episode__chapter__course")

    def chapter(self, obj):
        return obj.episode.chapter.title

    chapter.short_description = _("Chapter")

    def course(self, obj):
        return obj.episode.chapter.course.title

    course.short_description = _("Course")


@admin.register(ChapterTrack)
class ChapterTrackAdmin(BaseModelAdmin):
    list_display = ["user", "chapter", "course", "is_watch", "created_at"]
    list_filter = ["is_watch", "chapter", "chapter__course", "created_at"]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "chapter__title",
    ]
    list_editable = ["is_watch"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (_("Tracking Information"), {"fields": ("user", "chapter")}),
        (_("Watch Status"), {"fields": ("is_watch",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "chapter", "chapter__course")

    def course(self, obj):
        return obj.chapter.course.title

    course.short_description = _("Course")


@admin.register(CourseTrack)
class CourseTrackAdmin(BaseModelAdmin):
    list_display = ["user", "course", "is_watch", "created_at"]
    list_filter = ["is_watch", "course", "created_at"]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "course__title",
    ]
    list_editable = ["is_watch"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (_("Tracking Information"), {"fields": ("user", "course")}),
        (_("Watch Status"), {"fields": ("is_watch",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "course")

    def get_list_display(self, request):
        list_display = super().get_list_display(request)
        # Add custom displays
        list_display = list(list_display)
        if "course" in list_display:
            course_index = list_display.index("course")
            list_display[course_index] = "course_display"
        if "is_watch" in list_display:
            watch_index = list_display.index("is_watch")
            list_display[watch_index] = "is_watch_display"
        return list_display

    def course_display(self, obj):
        return format_html('<span style="color: #007bff;">{}</span>', obj.course.title)

    course_display.short_description = _("Course")
    course_display.admin_order_field = "course"

    def is_watch_display(self, obj):
        if obj.is_watch:
            return format_html(
                '<span style="color: #28a745; font-weight: bold;">✓ {}</span>',
                _("Watched"),
            )
        return format_html('<span style="color: #6c757d;">○ {}</span>', _("Not Watched"))

    is_watch_display.short_description = _("Watch Status")
    is_watch_display.admin_order_field = "is_watch"


@admin.register(FAQ)
class FAQAdmin(BaseModelAdmin):
    list_display = [
        "question_display",
        "course",
        "priority",
        "is_active",
        "created_at",
    ]
    list_filter = [
        "is_active",
        "course",
        "priority",
        "created_at",
    ]
    search_fields = [
        "question",
        "answer",
        "course__title",
    ]
    list_editable = ["priority", "is_active"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (_("FAQ Information"), {"fields": ("course", "question", "answer")}),
        (_("Display Settings"), {"fields": ("priority", "is_active")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("course")

    def question_display(self, obj):
        """Display truncated question for better readability in list view"""
        question = obj.question[:60] + "..." if len(obj.question) > 60 else obj.question
        return format_html('<span style="font-weight: 500;">{}</span>', question)

    question_display.short_description = _("Question")
    question_display.admin_order_field = "question"


@admin.register(FavoriteCourse)
class FavoriteCourseAdmin(BaseModelAdmin):
    list_display = ["user", "course", "is_favorited", "created_at"]
    list_filter = ["is_favorited", "course", "created_at"]
    search_fields = [
        "user__username",
        "user__first_name",
        "user__last_name",
        "course__title",
    ]
    list_editable = ["is_favorited"]
    readonly_fields = ["created_at"]

    fieldsets = (
        (_("Favorite Information"), {"fields": ("user", "course", "is_favorited")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "course")
