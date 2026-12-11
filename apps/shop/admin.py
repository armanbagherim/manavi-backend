import nested_admin
from django.contrib import admin
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from tinymce.widgets import TinyMCE
from unfold.widgets import UnfoldAdminTextareaWidget

from apps.base.admin import CommentGenericInline
from apps.dashboard.admin import TabularInline
from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .models import Category, Product, ProductDiscount


class ProductDiscountInline(TabularInline):
    model = ProductDiscount
    extra = 1
    fields = ["discount_type", "discount_amount", "is_active"]
    tab = True
    verbose_name = _("Discount")
    verbose_name_plural = _("Discounts")

    def get_extra(self, request, obj=None, **kwargs):
        """Show more episode fields in the chapter inline."""
        if obj:
            return 0
        return 1


@admin.register(ProductDiscount)
class ProductDiscountAdmin(BaseModelAdmin):
    list_display = [
        "product",
        "discount_type",
        "discount_amount_display",
        "is_active",
        "created_at",
    ]
    list_filter = [
        "is_active",
        "discount_type",
        ("product", PersianAutocompleteSelectFilter),
        "created_at",
    ]
    search_fields = ["product__title", "product__sub_title"]
    autocomplete_fields = ["product"]
    list_editable = ["is_active"]
    readonly_fields = ["created_at"]
    list_filter_submit = True

    fieldsets = (
        (
            _("Discount Information"),
            {"fields": ("product", "discount_type", "discount_amount")},
        ),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("product")

    def discount_amount_display(self, obj):
        if obj.discount_type == ProductDiscount.DiscountType.PERCENT:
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
    list_display = ("title", "is_active", "created_at")
    list_filter = (
        "is_active",
        ("parent", PersianAutocompleteSelectFilter),
        "created_at",
    )
    search_fields = ("title",)
    autocomplete_fields = ["parent"]
    ordering = ("title",)
    list_editable = ("is_active",)
    readonly_fields = ("slug", "created_at")
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("title", "slug", "parent")}),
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


@admin.register(Product)
class ProductAdmin(BaseModelAdmin):
    list_display = [
        "title_truncated",
        "sub_title_truncated",
        "category",
        "type_display",
        "price_display",
        "final_price_display",
        "has_discount_display",
        "quantity",
        "is_active",
        "created_at",
        "image_preview",
    ]
    list_filter = [
        "is_active",
        "type",
        ("category", PersianAutocompleteSelectFilter),
        "created_at",
    ]
    search_fields = [
        "title",
        "sub_title",
        "description",
        "category__title",
    ]
    autocomplete_fields = ["category"]
    list_editable = ["is_active", "quantity"]
    readonly_fields = [
        "created_at",
        "slug",
        "image_preview",
        "download_file_preview",
        "final_price_display",
        "has_discount_display",
    ]
    list_filter_submit = True
    filter_horizontal = ()

    inlines = [ProductDiscountInline, CommentGenericInline]

    fieldsets = (
        (
            _("Basic Information"),
            {
                "fields": ("title", "sub_title", "description", "slug", "category"),
                "classes": ("tab",),
            },
        ),
        (_("Rich Content"), {"fields": ("rich_content",), "classes": ("tab",)}),
        (
            _("Media"),
            {
                "fields": (
                    "image",
                    "image_preview",
                    "download_file",
                    "download_file_preview",
                ),
                "classes": ("tab",),
            },
        ),
        (_("Product Details"), {"fields": ("type", "quantity"), "classes": ("tab",)}),
        (
            _("Pricing"),
            {
                "fields": ("price", "final_price_display", "has_discount_display"),
                "classes": ("tab",),
            },
        ),
        (_("Status"), {"fields": ("is_active",), "classes": ("tab",)}),
        (_("Comments"), {"fields": [], "classes": ("tab", "CommentGenericInline")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("tab",)}),
    )

    formfield_overrides = {
        models.TextField: {
            "widget": TinyMCE(
                attrs={"cols": 80, "rows": 30},
            )
        },
    }

    def get_form(self, request, obj=None, **kwargs):
        """Override to set specific widget for description field."""
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["description"].widget = UnfoldAdminTextareaWidget(attrs={"rows": 6})
        return form

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("category").prefetch_related("discounts")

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
        if obj.type == Product.ProductType.DIGITAL:
            return format_html(
                '<span style="background-color: #17a2b8; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Digital"),
            )
        else:
            return format_html(
                '<span style="background-color: #6f42c1; color: white; padding: 2px 6px; border-radius: 3px; font-size: 11px;">{}</span>',
                _("Physical"),
            )

    type_display.short_description = _("Type")
    type_display.admin_order_field = "type"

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

    price_display.short_description = _("Price")
    price_display.admin_order_field = "price"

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

    def has_discount_display(self, obj):
        try:
            if obj.has_discount:
                discount = obj.active_discount
                if discount and discount.discount_type == ProductDiscount.DiscountType.PERCENT:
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

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 80px; height: 60px; object-fit: cover; border-radius: 8px; border: 2px solid #e5e7eb; box-shadow: 0 2px 4px rgba(0,0,0,0.1);" />',
                obj.image.url,
            )
        return format_html('<span style="color: #6c757d;">{}</span>', _("No Image"))

    image_preview.short_description = _("Image Preview")

    def download_file_preview(self, obj):
        if obj.download_file:
            file_extension = obj.download_file.name.split(".")[-1].lower()
            file_name = obj.download_file.name.split("/")[-1]

            # Define file type icons
            file_icons = {
                "pdf": "📄",
                "doc": "📝",
                "docx": "📝",
                "txt": "📄",
                "zip": "📦",
                "rar": "📦",
                "mp4": "🎥",
                "mp3": "🎵",
                "jpg": "🖼️",
                "jpeg": "🖼️",
                "png": "🖼️",
            }

            icon = file_icons.get(file_extension, "📁")

            return format_html(
                '<a href="{}" target="_blank" style="color: #007bff; text-decoration: none;">{} {}</a>',
                obj.download_file.url,
                icon,
                file_name,
            )
        return format_html('<span style="color: #6c757d;">{}</span>', _("No File"))

    download_file_preview.short_description = _("Download File Preview")
