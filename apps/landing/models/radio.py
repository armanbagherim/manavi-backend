from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel
from tinymce.models import HTMLField


class RadioStation(BaseModel):
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    description = models.TextField(verbose_name=_("Description"))
    stream_url = models.URLField(
        verbose_name=_("Stream URL"), blank=True, null=True
    )
    cover = models.ImageField(
        upload_to="radio/stations/covers/",
        verbose_name=_("Cover"),
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))

    class Meta:
        verbose_name = _("Radio Station")
        verbose_name_plural = _("Radio Stations")
        ordering = ["id"]

    def __str__(self):
        return self.title


class RadioTrack(BaseModel):
    station = models.ForeignKey(
        RadioStation,
        verbose_name=_("Station"),
        related_name="tracks",
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=255, verbose_name=_("Title"))
    audio = models.FileField(upload_to="radio/tracks/", verbose_name=_("Audio"))
    ordering = models.PositiveIntegerField(
        default=0, blank=True, verbose_name=_("Ordering")
    )
    is_active = models.BooleanField(default=True, verbose_name=_("Is Active"))

    class Meta:
        verbose_name = _("Radio Track")
        verbose_name_plural = _("Radio Tracks")
        ordering = ["ordering", "id"]

    def __str__(self):
        return self.title


class RadioPost(BaseModel):
    title = models.CharField("عنوان", max_length=255)
    summary = models.TextField("خلاصه", blank=True)
    content = HTMLField("متن نوشته")
    cover = models.ImageField("تصویر", upload_to="radio/posts/", blank=True, null=True)
    is_published = models.BooleanField("منتشر شود", default=False)

    class Meta:
        verbose_name = "نوشته رادیو"
        verbose_name_plural = "نوشته‌های رادیو"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.title


class RadioPostAudio(BaseModel):
    post = models.ForeignKey(RadioPost, on_delete=models.CASCADE, related_name="audios", verbose_name="نوشته")
    title = models.CharField("عنوان فایل صوتی", max_length=255)
    audio = models.FileField("فایل صوتی", upload_to="radio/posts/audio/")
    ordering = models.PositiveIntegerField("ترتیب", default=0)

    class Meta:
        verbose_name = "فایل صوتی"
        verbose_name_plural = "فایل‌های صوتی"
        ordering = ["ordering", "id"]

    def __str__(self):
        return self.title
