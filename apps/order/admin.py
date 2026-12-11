from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from nested_admin import NestedTabularInline
from unfold.admin import TabularInline

from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .models import Basket, BasketItem, Discount, Order, OrderItem, ShippingInformation


class ShippingInformationInline(NestedTabularInline):
    model = ShippingInformation
    extra = 1
    max_num = 1
    can_delete = True
    fields = (
        "full_name",
        "phone_number",
        "email",
        "province",
        "city",
        "address_text",
        "postal_code",
    )
    autocomplete_fields = ["province", "city"]


class BasketItemInline(TabularInline):
    model = BasketItem
    extra = 1
    fields = ("type_item", "product", "course", "quantity", "total_price_display")
    readonly_fields = ("total_price_display",)
    autocomplete_fields = ["product", "course"]
    ordering = ("-created_at",)
    tab = "Basket Items"  # This makes it appear only in the "Basket Items" tab

    def total_price_display(self, obj):
        if obj.pk:
            return format_html(
                '<span style="'
                "color: #20b2aa; "
                "font-weight: 700; "
                "font-family: 'Vazir', monospace; "
                "background: rgba(32, 178, 170, 0.1); "
                "padding: 3px 10px; "
                "border-radius: 8px; "
                "border: 1px solid rgba(32, 178, 170, 0.2); "
                "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1);"
                '">{} تومان</span>',
                f"{obj.total_price:,}",
            )
        return ""

    def get_extra(self, request, obj=None, **kwargs):
        if obj:
            return 0
        return 1

    total_price_display.short_description = _("Total Price")


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 1
    fields = ("type_item", "product", "course", "quantity", "price", "discount", "total_price")
    autocomplete_fields = ["product", "course", "discount"]
    ordering = ("-created_at",)
    tab = "Order Items"  # This makes it appear only in the "Order Items" tab

    def get_extra(self, request, obj=None, **kwargs):
        if obj:
            return 0
        return 1


@admin.register(Discount)
class DiscountAdmin(BaseModelAdmin):
    list_display = ("discount_code_display", "value", "type", "quantity", "user", "is_active", "created_at")
    list_filter = ("type", "is_active", ("user", PersianAutocompleteSelectFilter), "created_at")
    search_fields = ("discount_code", "user__username", "user__email", "user__first_name", "user__last_name")
    autocomplete_fields = ["user"]
    ordering = ("-created_at",)
    list_editable = ("is_active",)
    readonly_fields = ("created_at",)
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("discount_code", "user", "value", "type", "quantity")}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")

    def discount_code_display(self, obj):
        return format_html(
            '<span style="'
            "color: #20b2aa; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(32, 178, 170, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(32, 178, 170, 0.2); "
            "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1); "
            "letter-spacing: 1px;"
            '">🎫 {}</span>',
            obj.discount_code,
        )

    discount_code_display.short_description = _("Discount Code")


@admin.register(Basket)
class BasketAdmin(BaseModelAdmin):
    list_display = ("basket_identifier", "total_items_display", "total_price_display", "is_active", "created_at")
    list_filter = ("is_active", ("user", PersianAutocompleteSelectFilter), "created_at")
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name", "session_id")
    autocomplete_fields = ["user"]
    ordering = ("-created_at",)
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "total_items_display", "total_price_display")
    inlines = [BasketItemInline]
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("user", "session_id", "is_active"), "classes": ("tab",)}),
        (_("Summary"), {"fields": ("total_items_display", "total_price_display"), "classes": ("tab",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("tab",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user").prefetch_related("items")

    def basket_identifier(self, obj):
        if obj.user:
            return format_html(
                '<span style="'
                "color: #3b82f6; "
                "font-weight: 600; "
                "background: rgba(59, 130, 246, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(59, 130, 246, 0.2);"
                '">👤 {}</span>',
                obj.user.username,
            )
        else:
            return format_html(
                '<span style="'
                "color: #f59e0b; "
                "font-weight: 600; "
                "background: rgba(245, 158, 11, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(245, 158, 11, 0.2);"
                '">🌐 {}</span>',
                obj.session_id[:12] + "..." if len(obj.session_id) > 12 else obj.session_id,
            )

    basket_identifier.short_description = _("Basket Owner")

    def total_items_display(self, obj):
        return format_html(
            '<span style="'
            "color: #7c3aed; "
            "font-weight: 600; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(124, 58, 237, 0.1); "
            "padding: 2px 8px; "
            "border-radius: 12px; "
            "border: 1px solid rgba(124, 58, 237, 0.2); "
            "font-size: 11px;"
            '">📦 {}</span>',
            obj.total_items,
        )

    total_items_display.short_description = _("Total Items")

    def total_price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #20b2aa; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(32, 178, 170, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(32, 178, 170, 0.2); "
            "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1);"
            '">{} تومان</span>',
            f"{obj.total_price:,}",
        )

    total_price_display.short_description = _("Total Price")


@admin.register(BasketItem)
class BasketItemAdmin(BaseModelAdmin):
    list_display = ("basket", "item_display", "type_item", "quantity", "total_price_display", "created_at")
    list_filter = ("type_item", ("basket", PersianAutocompleteSelectFilter), "created_at")
    search_fields = (
        "basket__user__username",
        "product__title",
        "course__title",
    )
    autocomplete_fields = ["basket", "product", "course"]
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "total_price_display")
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("basket", "type_item", "quantity")}),
        (_("Item Details"), {"fields": ("product", "course")}),
        (_("Summary"), {"fields": ("total_price_display",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("basket__user", "product", "course")

    def item_display(self, obj):
        if obj.product:
            return format_html(
                '<span style="'
                "color: #3b82f6; "
                "font-weight: 600; "
                "background: rgba(59, 130, 246, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(59, 130, 246, 0.2);"
                '">📦 {}</span>',
                obj.product.title,
            )
        elif obj.course:
            return format_html(
                '<span style="'
                "color: #10b981; "
                "font-weight: 600; "
                "background: rgba(16, 185, 129, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(16, 185, 129, 0.2);"
                '">🎓 {}</span>',
                obj.course.title,
            )
        return format_html('<span style="' "color: #9ca3af; " "font-style: italic;" '">{}</span>', _("Unknown Item"))

    item_display.short_description = _("Item")

    def total_price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #20b2aa; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(32, 178, 170, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(32, 178, 170, 0.2); "
            "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1);"
            '">{} تومان</span>',
            f"{obj.total_price:,}",
        )

    total_price_display.short_description = _("Total Price")


@admin.register(Order)
class OrderAdmin(BaseModelAdmin):
    list_display = (
        "id",
        "user",
        "shipping_display",
        "price_display",
        "discount_display",
        "total_price_display",
        "status_display",
        "items_count_display",
        "created_at",
    )
    list_filter = ("status", ("user", PersianAutocompleteSelectFilter), "created_at")
    search_fields = (
        "user__username",
        "user__email",
        "user__first_name",
        "user__last_name",
        "tracking_number",
        "shipping_information__full_name",
        "shipping_information__phone_number",
        "shipping_information__email",
    )
    autocomplete_fields = ["user", "discount", "shipping"]
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "items_count_display")
    list_per_page = 25
    inlines = [OrderItemInline, ShippingInformationInline]
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("user", "shipping", "status", "tracking_number"), "classes": ("tab",)}),
        (_("Pricing"), {"fields": ("price", "discount", "total_price"), "classes": ("tab",)}),
        (_("Summary"), {"fields": ("items_count_display",), "classes": ("tab",)}),
        (_("Notes"), {"fields": ("notes",), "classes": ("tab",)}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("tab",)}),
    )

    def get_queryset(self, request):
        """Get queryset with optimizations and status filtering"""
        qs = (
            super()
            .get_queryset(request)
            .select_related("user", "discount", "shipping", "shipping_information__city", "shipping_information__province")
            .prefetch_related("items")
        )

        # Apply status filter if provided
        status_filter = request.GET.get("status")
        if status_filter and status_filter != "all":
            try:
                status_value = int(status_filter)
                qs = qs.filter(status=status_value)
            except (ValueError, TypeError):
                pass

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
        base_qs = (
            super()
            .get_queryset(request)
            .select_related("user", "discount", "shipping", "shipping_information__city", "shipping_information__province")
            .prefetch_related("items")
        )

        # Get status counts for tabs (using base queryset for accurate counts)
        status_counts = {}
        for status_choice in Order.OrderStatus.choices:
            status_value = status_choice[0]
            status_label = status_choice[1]
            count = base_qs.filter(status=status_value).count()
            status_counts[status_value] = {"label": status_label, "count": count, "url": f"?status={status_value}"}

        # Add "All" tab
        all_count = base_qs.count()
        status_counts["all"] = {"label": _("All Orders"), "count": all_count, "url": "?"}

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

    def shipping_info_detail_display(self, obj):
        """Display detailed shipping information in admin form"""
        if hasattr(obj, "shipping_information") and obj.shipping_information:
            shipping = obj.shipping_information
            return format_html(
                '<div style="background: #f8f9fa; padding: 15px; border-radius: 8px; border: 1px solid #e9ecef;">'
                '<div style="margin-bottom: 10px;">'
                '<strong style="color: #059669; font-size: 14px;">👤 {}</strong>'
                "</div>"
                '<div style="margin-bottom: 8px; color: #6b7280;">'
                "<strong>📞 Phone:</strong> {}"
                "</div>"
                '<div style="margin-bottom: 8px; color: #6b7280;">'
                "<strong>📧 Email:</strong> {}"
                "</div>"
                '<div style="margin-bottom: 8px; color: #6b7280;">'
                "<strong>📍 Location:</strong> {} - {}"
                "</div>"
                '<div style="margin-bottom: 8px; color: #6b7280;">'
                "<strong>📮 Postal Code:</strong> {}"
                "</div>"
                '<div style="color: #6b7280;">'
                "<strong>🏠 Address:</strong><br>{}"
                "</div>"
                "</div>",
                shipping.full_name,
                shipping.phone_number,
                shipping.email or _("Not provided"),
                shipping.city.title,
                shipping.province.title,
                shipping.postal_code,
                shipping.address_text,
            )
        return format_html(
            '<div style="background: #fff3cd; padding: 10px; border-radius: 6px; border: 1px solid #ffeaa7; color: #856404;">'
            "<strong>⚠️ {}</strong>"
            "</div>",
            _("No shipping information available for this order"),
        )

    shipping_info_detail_display.short_description = _("Shipping Information")

    def shipping_info_display(self, obj):
        """Display shipping information in list view"""
        if hasattr(obj, "shipping_information") and obj.shipping_information:
            shipping = obj.shipping_information
            return format_html(
                '<div style="max-width: 200px;">'
                '<div style="'
                "color: #20b2aa; "
                "font-weight: 600; "
                "font-size: 12px; "
                "margin-bottom: 2px;"
                '">👤 {}</div>'
                '<div style="'
                "color: #6b7280; "
                "font-size: 11px; "
                "margin-bottom: 2px;"
                '">📞 {}</div>'
                '<div style="'
                "color: #6b7280; "
                "font-size: 11px;"
                '">📍 {} - {}</div>'
                "</div>",
                shipping.full_name,
                shipping.phone_number,
                shipping.city.title,
                shipping.province.title,
            )
        return format_html(
            '<span style="' "color: #9ca3af; " "font-style: italic; " "font-size: 11px;" '">{}</span>', _("No Shipping Info")
        )

    shipping_info_display.short_description = _("Shipping Information")

    def price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #6b7280; "
            "font-weight: 500; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(107, 114, 128, 0.1); "
            "padding: 2px 8px; "
            "border-radius: 6px; "
            "border: 1px solid rgba(107, 114, 128, 0.2);"
            '">{} تومان</span>',
            f"{obj.price:,}",
        )

    price_display.short_description = _("Price")

    def discount_display(self, obj):
        if obj.discount:
            return format_html(
                '<span style="'
                "color: #dc2626; "
                "font-weight: 600; "
                "font-family: 'Vazir', monospace; "
                "background: rgba(220, 38, 38, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(220, 38, 38, 0.2);"
                '">-{} تومان</span>',
                f"{obj.discount_amount:,}",
            )
        return format_html(
            '<span style="' "color: #9ca3af; " "font-style: italic; " "font-size: 11px;" '">{}</span>', _("No Discount")
        )

    discount_display.short_description = _("Discount")

    def total_price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #20b2aa; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(32, 178, 170, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(32, 178, 170, 0.2); "
            "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1);"
            '">{} تومان</span>',
            f"{obj.total_price:,}",
        )

    total_price_display.short_description = _("Total Price")

    def status_display(self, obj):
        # Enhanced colors that work well in both light and dark modes
        status_colors = {
            0: "#f59e0b",  # Pending - Amber
            1: "#10b981",  # Confirmed - Emerald
            2: "#3b82f6",  # Processing - Blue
            3: "#8b5cf6",  # Shipped - Purple
            4: "#06b6d4",  # Delivered - Cyan
            5: "#ef4444",  # Cancelled - Red
            6: "#f97316",  # Refunded - Orange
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

    def items_count_display(self, obj):
        return format_html(
            '<span style="'
            "color: #7c3aed; "
            "font-weight: 600; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(124, 58, 237, 0.1); "
            "padding: 2px 8px; "
            "border-radius: 12px; "
            "border: 1px solid rgba(124, 58, 237, 0.2); "
            "font-size: 11px;"
            '">📦 {}</span>',
            obj.items_count,
        )

    items_count_display.short_description = _("Items Count")

    def shipping_info_detail_display(self, obj):
        if obj.shipping_information:
            shipping = obj.shipping_information
            return format_html(
                '<div style="max-width: 200px;">'
                '<div style="'
                "color: #20b2aa; "
                "font-weight: 600; "
                "font-size: 12px; "
                "margin-bottom: 2px;"
                '">👤 {}</div>'
                '<div style="'
                "color: #6b7280; "
                "font-size: 11px; "
                "margin-bottom: 2px;"
                '">📞 {}</div>'
                '<div style="'
                "color: #6b7280; "
                "font-size: 11px;"
                '">📍 {} - {}</div>'
                "</div>",
                shipping.full_name,
                shipping.phone_number,
                shipping.city.title,
                shipping.province.title,
            )
        return format_html(
            '<span style="' "color: #9ca3af; " "font-style: italic; " "font-size: 11px;" '">{}</span>', _("No Shipping Info")
        )

    shipping_info_detail_display.short_description = _("Shipping Information")

    def shipping_display(self, obj):
        """Display shipping method in list view"""
        if obj.shipping:
            return format_html(
                '<span style="'
                "color: #8b5cf6; "
                "font-weight: 600; "
                "font-size: 12px; "
                "background: rgba(139, 92, 246, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(139, 92, 246, 0.2);"
                '">🚚 {}</span>',
                obj.shipping.title,
            )
        return format_html(
            '<span style="' "color: #9ca3af; " "font-style: italic; " "font-size: 11px;" '">{}</span>', _("No Shipping")
        )

    shipping_display.short_description = _("Shipping Method")


@admin.register(OrderItem)
class OrderItemAdmin(BaseModelAdmin):
    list_display = ("order", "item_display", "type_item", "quantity", "price_display", "total_price_display", "created_at")
    list_filter = ("type_item", ("order", PersianAutocompleteSelectFilter), "created_at")
    search_fields = (
        "order__user__username",
        "product__title",
        "course__title",
    )
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)
    list_filter_submit = True

    fieldsets = (
        (_("Basic Information"), {"fields": ("order", "type_item", "quantity")}),
        (_("Item Details"), {"fields": ("product", "course")}),
        (_("Pricing"), {"fields": ("price", "discount", "total_price")}),
        (_("Timestamps"), {"fields": ("created_at",), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("order__user", "product", "course", "discount")

    def item_display(self, obj):
        if obj.product:
            return format_html(
                '<span style="'
                "color: #3b82f6; "
                "font-weight: 600; "
                "background: rgba(59, 130, 246, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(59, 130, 246, 0.2);"
                '">📦 {}</span>',
                obj.product.title,
            )
        elif obj.course:
            return format_html(
                '<span style="'
                "color: #10b981; "
                "font-weight: 600; "
                "background: rgba(16, 185, 129, 0.1); "
                "padding: 2px 8px; "
                "border-radius: 6px; "
                "border: 1px solid rgba(16, 185, 129, 0.2);"
                '">🎓 {}</span>',
                obj.course.title,
            )
        return format_html('<span style="' "color: #9ca3af; " "font-style: italic;" '">{}</span>', _("Unknown Item"))

    item_display.short_description = _("Item")

    def price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #6b7280; "
            "font-weight: 500; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(107, 114, 128, 0.1); "
            "padding: 2px 8px; "
            "border-radius: 6px; "
            "border: 1px solid rgba(107, 114, 128, 0.2);"
            '">{} تومان</span>',
            f"{obj.price:,}",
        )

    price_display.short_description = _("Price")

    def total_price_display(self, obj):
        return format_html(
            '<span style="'
            "color: #20b2aa; "
            "font-weight: 700; "
            "font-family: 'Vazir', monospace; "
            "background: rgba(32, 178, 170, 0.1); "
            "padding: 3px 10px; "
            "border-radius: 8px; "
            "border: 1px solid rgba(32, 178, 170, 0.2); "
            "box-shadow: 0 1px 3px rgba(32, 178, 170, 0.1);"
            '">{} تومان</span>',
            f"{obj.total_price:,}",
        )

    total_price_display.short_description = _("Total Price")
