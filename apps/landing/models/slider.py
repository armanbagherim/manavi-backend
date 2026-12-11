from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


hex_color_validator = RegexValidator(
    regex=r"^#(?:[0-9a-fA-F]{3}){1,2}$",
    message=_("Enter a valid hex color code like #FFFFFF."),
)


class Slider(BaseModel):
    name = models.CharField(max_length=255, verbose_name=_("Name"))
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    auto_play = models.BooleanField(default=True, verbose_name=_("Auto Play"))
    auto_play_interval = models.PositiveIntegerField(
        default=5000,
        validators=[MinValueValidator(1000), MaxValueValidator(600000)],
        verbose_name=_("Auto Play Interval (ms)"),
        help_text=_("Delay between slides in milliseconds."),
    )
    updated_at = models.DateTimeField(verbose_name=_("Updated At"), auto_now=True)
    updated_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Updated By"),
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = _("Slider")
        verbose_name_plural = _("Sliders")
        ordering = ["created_at", "id"]

    def __str__(self):
        return self.name


class SliderItem(BaseModel):
    slider = models.ForeignKey(
        Slider,
        verbose_name=_("Slider"),
        related_name="items",
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    description = models.TextField(blank=True, verbose_name=_("Description"))
    image = models.ImageField(
        upload_to="landing/slider/items/",
        verbose_name=_("Image"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "gif", "webp", "svg"]
            )
        ],
    )
    primary_button_text = models.CharField(
        max_length=100, blank=True, verbose_name=_("Primary Button Text")
    )
    primary_button_url = models.CharField(
        max_length=500, blank=True, verbose_name=_("Primary Button URL")
    )
    secondary_button_text = models.CharField(
        max_length=100, blank=True, verbose_name=_("Secondary Button Text")
    )
    secondary_button_url = models.CharField(
        max_length=500, blank=True, verbose_name=_("Secondary Button URL")
    )
    background_color = models.CharField(
        max_length=7,
        default="#FFFFFF",
        blank=True,
        validators=[hex_color_validator],
        verbose_name=_("Background Color"),
        help_text=_("Hex color code like #FFFFFF"),
    )
    sort_order = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name=_("Sort Order"),
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))
    updated_at = models.DateTimeField(verbose_name=_("Updated At"), auto_now=True)

    class Meta:
        verbose_name = _("Slide")
        verbose_name_plural = _("Slides")
        ordering = ["sort_order", "id"]

    def __str__(self):
        return self.title

    def clean(self):
        super().clean()
        button_pairs = [
            ("primary_button_text", "primary_button_url"),
            ("secondary_button_text", "secondary_button_url"),
        ]
        for text_field, url_field in button_pairs:
            text = getattr(self, text_field)
            url = getattr(self, url_field)
            if bool(text) != bool(url):
                raise ValidationError(
                    {
                        url_field: _(
                            "Button text and button URL must be provided together."
                        )
                    }
                )

    def save(self, *args, **kwargs):
        if self.sort_order is None:
            max_order = self.slider.items.aggregate(
                max_order=models.Max("sort_order")
            )["max_order"]
            self.sort_order = 0 if max_order is None else max_order + 1
        super().save(*args, **kwargs)
