import copy

from django.conf import settings
from django.contrib.contenttypes.admin import GenericTabularInline
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from jalali_date import date2jalali, datetime2jalali
from jalali_date.widgets import AdminJalaliDateWidget
from nested_admin.nested import NestedTabularInlineMixin
from unfold.admin import FORMFIELD_OVERRIDES_INLINE, StackedInline, TabularInline

from core.models import MoneyField, format_number_with_commas


class TabularInline(TabularInline):
    """
    Custom inline class for Django admin interface that organizes inline models
    into separate tabs based on specified class names.

    This class extends `admin.TabularInline` and adds functionality to dynamically
    assign inlines to specific tabs in the admin interface based on their class names.

    Usage:
        1. Define inline classes inheriting from `TabInline`.
        2. Specify these inline classes in the `inlines` attribute of your `ModelAdmin`.
        3. Use the `fieldsets` attribute to organize fields into tabs, using the `classes`
           attribute to specify which inline classes should appear in each tab.
    Example:
        class CategoryInline(TabInline):
            ...
        class MyModelAdmin(ModelAdmin):
            ...
            fieldsets = (
                ...,
                (
                    "Category Section",
                    {
                        "classes": ["tab", "CategoryInline" ],
                        "fields": [],
                    },
                ),
    """

    formfield_overrides = {
        models.DateField: {"widget": AdminJalaliDateWidget},
    }

    @property
    def class_name(self):
        return self.__class__.__name__

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        formset.class_name = self.class_name
        return formset

    def get_fieldsets(self, request, obj=None):
        fieldsets = dict(super().get_fieldsets(request, obj))
        new_fieldsets = []
        read_only_fields = self.get_readonly_fields(request, obj)

        for key, value in fieldsets.items():
            fields = value.get("fields", [])
            new_fields = []
            for field in fields:
                display_field = f"{field}_display"
                if display_field in read_only_fields:
                    new_fields.append(display_field)
                else:
                    new_fields.append(field)
            fieldsets[key]["fields"] = new_fields

            new_fieldsets.append((key, {"fields": new_fields, **fieldsets[key]}))

        return new_fieldsets

    def get_readonly_fields(self, request, obj=None):
        # NOTE: we remove default read-only fields methods and change them with a custom display method to control over value and output
        #       of them

        # Retrieve readonly fields from parent and ensure custom display fields are added
        readonly_fields = super().get_readonly_fields(request, obj)

        display_fields = []
        for field in readonly_fields:
            # custom display fields on model admin don't has field on model
            try:
                obj_field = self.model._meta.get_field(field)
            except Exception:
                display_fields.append(field)
                continue

            display_field = f"{field}_display"

            def custom_field(obj, field=field, obj_field=obj_field):
                return self.get_field_display(obj, field, obj_field)

            custom_field.short_description = obj_field.verbose_name
            setattr(self, display_field, custom_field)

            display_fields.append(display_field)

        if "slug" not in readonly_fields and hasattr(self.model, "slug"):
            display_fields.append("slug")

        return display_fields

    def get_field_display(self, obj, field_name, db_field):
        value = getattr(obj, field_name, None)
        if isinstance(db_field, models.DateTimeField):
            strftime = settings.JALALI_DATE_DEFAULTS["Strftime"]["datetime"]
            value = datetime2jalali(value).strftime(strftime)
        elif isinstance(db_field, models.DateField):
            strftime = settings.JALALI_DATE_DEFAULTS["Strftime"]["date"]
            value = date2jalali(value).strftime(strftime)
        elif isinstance(db_field, MoneyField):
            value = format_number_with_commas(value)
        return format_html("<span>{}</span>", value if type(value) is not None else "-")


class StackedInline(StackedInline):
    """
    Custom inline class for Django admin interface that organizes inline models
    into separate tabs based on specified class names.

    This class extends `admin.StackedInline` and adds functionality to dynamically
    assign inlines to specific tabs in the admin interface based on their class names.

    Usage:
        1. Define inline classes inheriting from `TabInline`.
        2. Specify these inline classes in the `inlines` attribute of your `ModelAdmin`.
        3. Use the `fieldsets` attribute to organize fields into tabs, using the `classes`
           attribute to specify which inline classes should appear in each tab.
    Example:
        class CategoryInline(TabInline):
            ...
        class MyModelAdmin(ModelAdmin):
            ...
            fieldsets = (
                ...,
                (
                    "Category Section",
                    {
                        "classes": ["tab", "CategoryInline" ],
                        "fields": [],
                    },
                ),
    """

    formfield_overrides = {
        models.DateField: {"widget": AdminJalaliDateWidget},
    }

    @property
    def class_name(self):
        return self.__class__.__name__

    def get_formset(self, request, obj: None = ..., **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        formset.class_name = self.class_name
        return formset

    def get_fieldsets(self, request, obj=None):
        fieldsets = dict(super().get_fieldsets(request, obj))
        new_fieldsets = []
        read_only_fields = self.get_readonly_fields(request, obj)

        for key, value in fieldsets.items():
            fields = value.get("fields", [])
            new_fields = []
            for field in fields:
                display_field = f"{field}_display"
                if display_field in read_only_fields:
                    new_fields.append(display_field)
                else:
                    new_fields.append(field)
            fieldsets[key]["fields"] = new_fields

            new_fieldsets.append((key, {"fields": new_fields, **fieldsets[key]}))

        return new_fieldsets

    def get_readonly_fields(self, request, obj=None):
        # NOTE: we remove default read-only fields methods and change them with a custom display method to control over value and output
        #       of them

        # Retrieve readonly fields from parent and ensure custom display fields are added
        readonly_fields = super().get_readonly_fields(request, obj)

        display_fields = []
        for field in readonly_fields:
            # custom display fields on model admin don't has field on model
            try:
                obj_field = self.model._meta.get_field(field)
            except Exception:
                display_fields.append(field)
                continue

            display_field = f"{field}_display"

            def custom_field(obj, field=field, obj_field=obj_field):
                return self.get_field_display(obj, field, obj_field)

            custom_field.short_description = obj_field.verbose_name
            setattr(self, display_field, custom_field)

            display_fields.append(display_field)

        if "slug" not in readonly_fields and hasattr(self.model, "slug"):
            display_fields.append("slug")

        return display_fields

    def get_field_display(self, obj, field_name, db_field):
        value = getattr(obj, field_name, None)
        if isinstance(db_field, models.DateTimeField):
            strftime = settings.JALALI_DATE_DEFAULTS["Strftime"]["datetime"]
            value = datetime2jalali(value).strftime(strftime)
        elif isinstance(db_field, models.DateField):
            strftime = settings.JALALI_DATE_DEFAULTS["Strftime"]["date"]
            value = date2jalali(value).strftime(strftime)
        elif isinstance(db_field, MoneyField):
            value = format_number_with_commas(value)

        return format_html("<span>{}</span>", value if type(value) is not None else "-")


class CustomGenericTabularInline(GenericTabularInline):
    def __init__(self, *args, **kwargs):
        new_formfield_overrides = copy.deepcopy(self.formfield_overrides)

        default_overrides = FORMFIELD_OVERRIDES_INLINE
        if new_formfield_overrides:
            default_overrides.update(new_formfield_overrides)
        self.formfield_overrides = default_overrides
        super().__init__(*args, **kwargs)

    @property
    def class_name(self):
        return self.__class__.__name__

    def get_formset(self, request, obj=None, **kwargs):
        formset = super().get_formset(request, obj, **kwargs)
        formset.class_name = self.class_name
        return formset


class CustomNestedTabularInline(NestedTabularInlineMixin, TabularInline):
    template = "nested_inlines/tabular.html"
    formfield_overrides = FORMFIELD_OVERRIDES_INLINE
    readonly_preprocess_fields = {}
    ordering_field = None
    hide_ordering_field = False
    sortable_options = []
