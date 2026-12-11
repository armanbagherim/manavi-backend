from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple, Type

from django import forms
from django.contrib.contenttypes.models import ContentType
from django.db import models


def _object_display_label(obj: models.Model, label_attr_names: Sequence[str]) -> str:
    for attr_name in label_attr_names:
        if hasattr(obj, attr_name):
            value = getattr(obj, attr_name)
            if isinstance(value, str) and value:
                return value
    return str(obj)


def build_generic_object_choices(
    model_classes: Iterable[Type[models.Model]],
    limit_per_model: int = 200,
    label_attr_names: Sequence[str] = ("title", "name"),
    group_by_model: bool = True,
    empty_label: str | None = "---------",
) -> List[Tuple[str, str]] | List[Tuple[str, List[Tuple[str, str]]]]:
    choices: List[Tuple[str, str]] | List[Tuple[str, List[Tuple[str, str]]]] = []

    if empty_label is not None and not group_by_model:
        # For grouped choices, Django ignores a leading ("", label) tuple,
        # so we only prepend it when not grouping.
        choices.append(("", empty_label))

    for model_class in model_classes:
        ct = ContentType.objects.get_for_model(model_class)
        value_prefix = f"{ct.app_label}.{ct.model}"  # stable identifier
        queryset = (
            model_class.objects.all().only("id").order_by("-id")[:limit_per_model]
        )
        model_choices: List[Tuple[str, str]] = []
        verbose_group_label = getattr(
            model_class._meta, "verbose_name_plural", model_class.__name__
        ).title()

        for obj in queryset:
            label = _object_display_label(obj, label_attr_names)
            model_choices.append((f"{value_prefix}:{obj.pk}", f"{label}"))

        if group_by_model:
            choices.append((verbose_group_label, model_choices))
        else:
            choices.extend(model_choices)

    return choices


class GenericContentObjectWidget(forms.Select):
    pass


class GenericContentObjectField(forms.ChoiceField):
    def __init__(
        self,
        *,
        model_classes: Iterable[Type[models.Model]],
        limit_per_model: int = 200,
        label_attr_names: Sequence[str] = ("title", "name"),
        group_by_model: bool = True,
        empty_label: str | None = "---------",
        **kwargs,
    ) -> None:
        choices = build_generic_object_choices(
            model_classes=model_classes,
            limit_per_model=limit_per_model,
            label_attr_names=label_attr_names,
            group_by_model=group_by_model,
            empty_label=empty_label,
        )
        widget = kwargs.pop("widget", GenericContentObjectWidget)
        super().__init__(choices=choices, widget=widget, **kwargs)

    @staticmethod
    def parse_value(value: str) -> Tuple[ContentType, int]:
        # value format: "app_label.model:object_id"
        app_model, object_id_str = value.split(":", 1)
        app_label, model = app_model.split(".", 1)
        content_type = ContentType.objects.get_by_natural_key(app_label, model)
        object_id = int(object_id_str)
        return content_type, object_id
