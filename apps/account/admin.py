from datetime import timedelta
from typing import Any

import nested_admin
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.contrib.auth.models import Group
from django.db import models
from django.db.models import Q
from django.db.models.query import QuerySet
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.decorators import action
from unfold.forms import AdminPasswordChangeForm

from apps.dashboard.admin import TabularInline
from apps.messaging.admin import AddUserToGroupMixin
from core.admin import BaseModelAdmin, PersianAutocompleteSelectFilter

from .forms import AdminUserCreationForm, NormalUserCreationForm
from .models import (
    Address,
    AdminUserProxy,
    CustomerUserProxy,
    NewUserProxy,
    NormalUserProxy,
    TeacherUserProxy,
    User,
    WriterUserProxy,
)


class AddressInline(TabularInline):
    """Inline admin for Address model."""

    model = Address
    extra = 1
    fields = ("address_text", "province", "city", "postal_code", "is_active")
    autocomplete_fields = ["province", "city"]
    tab = True
    verbose_name = _("Address")
    verbose_name_plural = _("Addresses")
    # readonly_fields = ("created_at", "updated_at")
    # ordering = ("-is_active", "-created_at")

    def get_extra(self, request, obj=None, **kwargs):
        if obj:
            return 0
        return 1


@admin.register(Address)
class AddressAdmin(BaseModelAdmin):
    """Admin interface for Address model."""

    list_display = ("user", "title_truncated", "receiver_name_truncated", "city", "province", "is_active", "created_at")
    list_filter = (
        "is_active",
        ("province", PersianAutocompleteSelectFilter),
        ("city", PersianAutocompleteSelectFilter),
        "created_at",
    )
    search_fields = ("user__username", "user__first_name", "user__last_name", "receiver_name", "title")
    autocomplete_fields = ["user", "province", "city"]
    readonly_fields = ("created_at", "updated_at")
    list_filter_submit = True

    fieldsets = (
        (_("User Information"), {"fields": ("user",)}),
        (_("Address Details"), {"fields": ("title", "receiver_name", "phone_number")}),
        (_("Location"), {"fields": ("province", "city", "postal_code")}),
        (_("Status"), {"fields": ("is_active",)}),
        (_("Timestamps"), {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user")

    def title_truncated(self, obj):
        """Display truncated title with ellipsis."""
        if obj.title:
            return obj.title[:30] + "..." if len(obj.title) > 30 else obj.title
        return "-"

    title_truncated.short_description = _("Title")
    title_truncated.admin_order_field = "title"

    def receiver_name_truncated(self, obj):
        """Display truncated receiver name with ellipsis."""
        if obj.receiver_name:
            return obj.receiver_name[:30] + "..." if len(obj.receiver_name) > 30 else obj.receiver_name
        return "-"

    receiver_name_truncated.short_description = _("Receiver Name")
    receiver_name_truncated.admin_order_field = "receiver_name"


@admin.register(AdminUserProxy)
class AdminUserAdmin(AddUserToGroupMixin, BaseModelAdmin, DjangoUserAdmin):
    add_form = AdminUserCreationForm
    change_password_form = AdminPasswordChangeForm
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "is_active",
        "is_superuser",
    )
    list_filter = ("is_staff", "is_superuser", "is_active", "groups")
    search_fields = ("username", "first_name", "last_name", "email")

    add_form_template = "admin/auth/user/add_form.html"
    fieldsets = (
        (_("General"), {"classes": ["tab"], "fields": ("username",)}),
        (
            _("Personal Info"),
            {"classes": ["tab"], "fields": ("first_name", "last_name", "email")},
        ),
        (
            _("Permissions"),
            {
                "classes": ["tab"],
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                ),
            },
        ),
        (
            _("Important dates"),
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "first_name",
                    "last_name",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    ordering = ("id",)

    def get_queryset(self, request):
        return super().get_queryset(request).filter((Q(is_staff=True) | Q(is_superuser=True)))


@admin.register(NormalUserProxy)
class NormalUserProxyAdmin(AddUserToGroupMixin, BaseModelAdmin, DjangoUserAdmin):
    add_form = NormalUserCreationForm
    list_display = ("username", "full_name", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    inlines = [AddressInline]

    add_form_template = "admin/auth/user/add_form.html"
    fieldsets = (
        (_("general"), {"classes": ["tab"], "fields": ("first_name", "last_name")}),
        (
            _("Contact Info"),
            {
                "classes": ["tab"],
                "fields": (
                    "username",
                    "email",
                ),
            },
        ),
        (
            _("Important dates"),
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "first_name",
                    "last_name",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    ordering = ("id",)
    actions_detail = [
        "open_wallet",
        "change_detail_action_unblock",
        "change_detail_action_block",
    ]

    def get_queryset(self, request):
        return (
            super()
            .get_queryset(request)
            .filter(is_staff=False)
            .exclude(is_superuser=True)
            .exclude(groups__name__in=["Writer", "Teacher"])
        )

    @action(description=_("wallet"), url_path="wallet")
    def open_wallet(self, request: HttpRequest, object_id: int):
        user = User.objects.get(pk=object_id)

        return redirect(reverse_lazy("admin:wallet_wallet_change", args=(user.wallet_id,)))

    @action(
        description=_("block & deactivate"),
        url_path="block",
        attrs={"style": "background-color: #ff7675;color:white;"},
    )
    def change_detail_action_block(self, request: HttpRequest, object_id: int):
        messages.info(request, _("user blocked"))
        User.objects.filter(pk=object_id).update(is_active=False)
        return redirect(reverse_lazy("admin:account_customeruserproxy_change", args=(object_id,)))

    @action(
        description=_("unblock & activate"),
        url_path="unblock",
        attrs={"style": "background-color: #00cec9;color:white;"},
    )
    def change_detail_action_unblock(self, request: HttpRequest, object_id: int):
        messages.success(request, _("user unblocked"))

        User.objects.filter(pk=object_id).update(is_active=True)
        return redirect(reverse_lazy("admin:account_customeruserproxy_change", args=(object_id,)))

    def get_actions_detail(self, request, object_id: int = None):
        user = User.objects.get(id=object_id)
        actions = []

        for a in self._get_base_actions_detail():
            if user.is_active:
                if "change_detail_action_unblock" in a.action_name:
                    continue
            else:
                if "change_detail_action_block" in a.action_name:
                    continue

            actions.append(a)

        return self._filter_unfold_actions_by_permissions(request, actions)


@admin.register(NewUserProxy)
class NewUserProxyAdmin(BaseModelAdmin):
    list_display = (
        "first_name",
        "last_name",
        "username",
    )
    search_fields = ("username", "first_name", "last_name", "email")

    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        user = User.objects.get(id=object_id)
        if user.is_superuser or user.is_staff:
            return redirect(reverse_lazy("admin:account_adminuserproxy_change", args=(object_id,)))
        else:
            return redirect(reverse_lazy("admin:account_normaluserproxy_change", args=(object_id,)))

    def get_queryset(self, request: HttpRequest) -> QuerySet[Any]:
        start_time = (timezone.now() - timedelta(days=1)).date()
        return NewUserProxy.objects.filter(date_joined__date__gte=start_time)


@admin.register(TeacherUserProxy)
class TeacherUserAdmin(AddUserToGroupMixin, BaseModelAdmin, DjangoUserAdmin):
    add_form = NormalUserCreationForm
    list_display = ("username", "first_name", "last_name", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    # inlines = [AddressInline]

    add_form_template = "admin/auth/user/add_form.html"
    fieldsets = (
        (_("general"), {"classes": ["tab"], "fields": ("first_name", "last_name")}),
        (
            _("Contact Info"),
            {
                "classes": ["tab"],
                "fields": (
                    "username",
                    "email",
                ),
            },
        ),
        (
            _("Important dates"),
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "first_name",
                    "last_name",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    ordering = ("id",)

    def save_model(self, request, obj, form, change):
        """Automatically assign the user to the Teacher group when creating."""
        super().save_model(request, obj, form, change)
        if not change:  # Only for new users
            from django.contrib.auth.models import Group

            teacher_group, created = Group.objects.get_or_create(name="Teacher")
            obj.groups.add(teacher_group)
            # Set is_staff=True so they can access admin panel
            obj.is_staff = True
            obj.save()

    def get_queryset(self, request):
        return super().get_queryset(request).filter(groups__name="Teacher")


@admin.register(WriterUserProxy)
class WriterUserAdmin(AddUserToGroupMixin, BaseModelAdmin, DjangoUserAdmin):
    add_form = NormalUserCreationForm
    list_display = ("username", "first_name", "last_name", "email", "is_active")
    list_filter = ("is_active",)
    search_fields = ("username", "first_name", "last_name", "email")
    # inlines = [AddressInline]

    add_form_template = "admin/auth/user/add_form.html"
    fieldsets = (
        (_("general"), {"classes": ["tab"], "fields": ("first_name", "last_name")}),
        (
            _("Contact Info"),
            {
                "classes": ["tab"],
                "fields": (
                    "username",
                    "email",
                ),
            },
        ),
        (
            _("Important dates"),
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "first_name",
                    "last_name",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    ordering = ("id",)

    def save_model(self, request, obj, form, change):
        """Automatically assign the user to the Writer group when creating."""
        super().save_model(request, obj, form, change)
        if not change:  # Only for new users
            from django.contrib.auth.models import Group

            writer_group, created = Group.objects.get_or_create(name="Writer")
            obj.groups.add(writer_group)
            # Set is_staff=True so they can access admin panel
            obj.is_staff = True
            obj.save()

    def get_queryset(self, request):
        return super().get_queryset(request).filter(groups__name="Writer")


@admin.register(CustomerUserProxy)
class CustomerUserProxyAdmin(AddUserToGroupMixin, BaseModelAdmin, DjangoUserAdmin):
    add_form = NormalUserCreationForm
    list_display = ("username", "first_name", "last_name", "email", "is_active", "orders_count")
    list_filter = ("is_active", "orders__status")
    search_fields = ("username", "first_name", "last_name", "email")
    inlines = [AddressInline]

    add_form_template = "admin/auth/user/add_form.html"
    fieldsets = (
        (_("general"), {"classes": ["tab"], "fields": ("first_name", "last_name")}),
        (
            _("Contact Info"),
            {
                "classes": ["tab"],
                "fields": (
                    "username",
                    "email",
                ),
            },
        ),
        (
            _("Important dates"),
            {"classes": ["tab"], "fields": ("last_login", "date_joined")},
        ),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": (
                    "first_name",
                    "last_name",
                    "username",
                    "password1",
                    "password2",
                ),
            },
        ),
    )
    ordering = ("id",)
    actions_detail = [
        "open_wallet",
        "change_detail_action_unblock",
        "change_detail_action_block",
    ]

    def get_queryset(self, request):
        from apps.order.models import Order

        return (
            super()
            .get_queryset(request)
            .filter(
                orders__status__in=[1, 2, 3, 4, 5]  # CONFIRMED, PROCESSING, SHIPPED, DELIVERED, CANCELLED
            )
            .distinct()
        )

    def orders_count(self, obj):
        """Return the number of orders for this customer."""
        return obj.orders.filter(status__in=[1, 2, 3, 4, 5]).count()

    orders_count.short_description = _("Orders Count")

    @action(description=_("wallet"), url_path="wallet")
    def open_wallet(self, request: HttpRequest, object_id: int):
        user = User.objects.get(pk=object_id)
        return redirect(reverse_lazy("admin:payment_wallet_change", args=(user.wallet_id,)))

    @action(
        description=_("block & deactivate"),
        url_path="block",
        attrs={"style": "background-color: #ff7675;color:white;"},
    )
    def change_detail_action_block(self, request: HttpRequest, object_id: int):
        messages.info(request, _("user blocked"))
        User.objects.filter(pk=object_id).update(is_active=False)
        return redirect(reverse_lazy("admin:account_customeruserproxy_change", args=(object_id,)))

    @action(
        description=_("unblock & activate"),
        url_path="unblock",
        attrs={"style": "background-color: #00cec9;color:white;"},
    )
    def change_detail_action_unblock(self, request: HttpRequest, object_id: int):
        messages.success(request, _("user unblocked"))
        User.objects.filter(pk=object_id).update(is_active=True)
        return redirect(reverse_lazy("admin:account_customeruserproxy_change", args=(object_id,)))

    def get_actions_detail(self, request, object_id: int = None):
        user = User.objects.get(id=object_id)
        actions = []

        for a in self._get_base_actions_detail():
            if user.is_active:
                if "change_detail_action_unblock" in a.action_name:
                    continue
            else:
                if "change_detail_action_block" in a.action_name:
                    continue

            actions.append(a)

        return self._filter_unfold_actions_by_permissions(request, actions)


admin.site.unregister(Group)


@admin.register(Group)
class GroupAdmin(BaseModelAdmin):
    list_display = ("name_display",)

    def name_display(self, obj):
        from core.templatetags.group_translations import translate_group_name

        return translate_group_name(obj.name)

    name_display.short_description = _("Name")


# registered only for autocomplete fields to work
@admin.register(User)
class UserAdmin(BaseModelAdmin):
    ordering = [
        "id",
    ]
    exclude = ("username",)
    search_fields = ("username", "first_name", "last_name", "email", "phone_number", "national_code")

    def get_queryset(self, request):
        """Filter queryset based on context."""
        queryset = super().get_queryset(request)

        # Check if this is being called from Course admin autocomplete for author field
        if (
            "field_name" in request.GET
            and request.GET["field_name"] == "author"
            and "app_label" in request.GET
            and request.GET["app_label"] == "courses"
            and "model_name" in request.GET
            and request.GET["model_name"] == "course"
        ):
            # For Course admin author field, include both teachers and superusers
            return queryset.filter(models.Q(groups__name="Teacher") | models.Q(is_superuser=True)).distinct()

        # Check if this is being called from Blog admin autocomplete for author field
        elif (
            "field_name" in request.GET
            and request.GET["field_name"] == "author"
            and "app_label" in request.GET
            and request.GET["app_label"] == "blog"
            and "model_name" in request.GET
            and request.GET["model_name"] == "post"
        ):
            # For Blog admin author field, include both writers and superusers
            return queryset.filter(models.Q(groups__name="Writer") | models.Q(is_superuser=True)).distinct()

        return queryset

    def change_view(
        self,
        request: HttpRequest,
        object_id: str,
        form_url: str = ...,
        extra_context: dict[str, bool] | None = ...,
    ) -> HttpResponse:
        user = User.objects.get(pk=object_id)
        if user.is_staff or user.is_superuser:
            return redirect(reverse_lazy("admin:account_adminuserproxy_change", args=(object_id,)))
        return redirect(reverse_lazy("admin:account_normaluserproxy_change", args=(object_id,)))
