from django.db import models
from django.utils.translation import gettext_lazy as _
from tinymce.models import HTMLField

from core.models import BaseModel


class AboutUs(BaseModel):
    hero_image = models.ImageField(
        upload_to="landing/about-us/hero/",
        verbose_name=_("Hero Image"),
        null=True,
        blank=True,
    )
    hero_image_mobile = models.ImageField(
        upload_to="landing/about-us/hero-mobile/",
        verbose_name=_("Hero Image Mobile"),
        null=True,
        blank=True,
    )
    spiritual_goals_image = models.ImageField(
        upload_to="landing/about-us/spiritual-goals/",
        verbose_name=_("Spiritual Goals Image"),
        null=True,
        blank=True,
        help_text=_("Use a genuine, owner-approved portrait. Leave empty until one is supplied."),
    )
    journey_start_summary = HTMLField(
        verbose_name=_("Journey Start Summary"),
        null=True,
        blank=True,
    )
    about = HTMLField(
        verbose_name=_("About"),
        null=True,
        blank=True,
    )
    about_video = models.FileField(
        upload_to="landing/about-us/videos/",
        verbose_name=_("About Video"),
        null=True,
        blank=True,
    )
    our_mission = HTMLField(
        verbose_name=_("Our Mission"),
        null=True,
        blank=True,
    )
    our_goals = models.ManyToManyField(
        "base.Banner",
        verbose_name=_("Our Goals"),
    )
    update_date = models.DateTimeField(
        verbose_name=_("Update Date"),
        auto_now=True,
    )
    updated_by = models.ForeignKey(
        "account.User",
        verbose_name=_("Updated By"),
        on_delete=models.CASCADE,
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = _("About Us")
        verbose_name_plural = _("About Us")

    def __str__(self):
        return f"About Us - {self.update_date.strftime('%Y-%m-%d') if self.update_date else 'Not Updated'}"
