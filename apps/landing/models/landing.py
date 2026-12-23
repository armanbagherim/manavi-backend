from django.core.validators import FileExtensionValidator, URLValidator
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class LandingStatistics(BaseModel):
    """Dynamic statistics for landing pages"""

    landing = models.ForeignKey(
        "Landing",
        verbose_name=_("Landing"),
        related_name="statistics",
        on_delete=models.CASCADE,
    )
    title = models.CharField(max_length=256, verbose_name=_("Title"))
    value = models.CharField(max_length=256, verbose_name=_("Value"))

    class Meta:
        verbose_name = _("Landing Statistic")
        verbose_name_plural = _("Landing Statistics")
        ordering = ["id"]

    def __str__(self):
        return f"{self.title}: {self.value}"


class Landing(BaseModel):
    introduction_text = models.TextField(blank=True, default="", verbose_name="متن معرفی صفحه اصلی")
    hero_heading = models.CharField(max_length=180, blank=True, default="آموزش معنوی و طریق شکرگزاری")
    hero_subtitle = models.CharField(max_length=180, blank=True, default="")
    hero_description = models.TextField(blank=True, default="")
    hero_primary_label = models.CharField(max_length=80, blank=True, default="مشاهده دوره‌ها")
    hero_primary_url = models.CharField(max_length=500, blank=True, default="/courses")
    hero_secondary_label = models.CharField(max_length=80, blank=True, default="")
    hero_secondary_url = models.CharField(max_length=500, blank=True, default="")
    hero_is_visible = models.BooleanField(default=True)
    hero_audio = models.FileField(
        upload_to="landing/prayer/",
        verbose_name="فایل صوتی دعای شکرگزاری",
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["mp3", "wav", "ogg", "m4a", "aac", "flac", "opus", "webm"])],
    )
    support_heading = models.CharField(max_length=180, blank=True, default="حمایت از مسیر شکرگزاری", verbose_name="عنوان باکس همراهی")
    support_description = models.TextField(blank=True, default="", verbose_name="متن باکس همراهی")
    support_audio = models.FileField(
        upload_to="landing/support/",
        verbose_name="فایل صوتی باکس همراهی",
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["mp3", "wav", "ogg", "m4a", "aac", "flac", "opus", "webm"])],
    )
    support_is_visible = models.BooleanField(default=True, verbose_name="نمایش باکس همراهی")
    announcement_message = models.CharField(max_length=500, blank=True, default="")
    announcement_link_label = models.CharField(max_length=80, blank=True, default="")
    announcement_link_url = models.CharField(max_length=500, blank=True, default="")
    announcement_is_active = models.BooleanField(default=False)
    announcement_starts_at = models.DateTimeField(null=True, blank=True)
    announcement_ends_at = models.DateTimeField(null=True, blank=True)

    def clean(self):
        super().clean()
        for prefix in ("hero_primary", "hero_secondary", "announcement_link"):
            label, url = getattr(self, f"{prefix}_label"), getattr(self, f"{prefix}_url")
            if bool(label) != bool(url):
                raise ValidationError({f"{prefix}_url": "عنوان و لینک باید با هم وارد شوند."})
            if url:
                if url.startswith("/") and not url.startswith("//") and not url.startswith("/\\"):
                    continue
                try:
                    URLValidator(schemes=["http", "https"])(url)
                except ValidationError:
                    raise ValidationError({f"{prefix}_url": "لینک باید مسیر داخلی یا نشانی HTTP(S) معتبر باشد."})
        if self.announcement_starts_at and self.announcement_ends_at and self.announcement_starts_at >= self.announcement_ends_at:
            raise ValidationError({"announcement_ends_at": "پایان باید پس از شروع باشد."})

    banner = models.FileField(
        upload_to="landing/banner/",
        verbose_name=_("Landing Banner"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg",
                    "jpeg",
                    "png",
                    "gif",
                    "webp",
                    "svg",
                ]
            )
        ],
    )
    banner_mobile = models.FileField(
        upload_to="landing/banner/",
        verbose_name=_("Landing Banner Mobile"),
        validators=[
            FileExtensionValidator(
                allowed_extensions=[
                    "jpg",
                    "jpeg",
                    "png",
                    "gif",
                    "webp",
                    "svg",
                ]
            )
        ],
        null=True,
        blank=True,
    )
    hero_image = models.ImageField(
        upload_to="landing/hero-image/",
        verbose_name=_("Hero Image"),
        null=True,
        blank=True,
    )
    hero_image_mobile = models.ImageField(
        upload_to="landing/hero-image/",
        verbose_name=_("Hero Image Mobile"),
        null=True,
        blank=True,
    )
    reviews = models.ManyToManyField("base.UserReview", verbose_name=_("User Reviews"))
    faqs = models.ManyToManyField("base.FAQ", verbose_name=_("FAQs"), blank=True)
    products = models.ManyToManyField(
        "shop.Product",
        verbose_name=_("Products"),
        related_name="landing_pages",
        blank=True,
    )

    discussions = models.ManyToManyField(
        "courses.Course",
        verbose_name=_("Discussions"),
        related_name="landing_discussions",
        blank=True,
    )
    podcasts = models.ManyToManyField(
        "courses.Course",
        verbose_name=_("Podcasts"),
        related_name="landing_podcasts",
        blank=True,
    )
    special_courses = models.ManyToManyField(
        "courses.Course",
        verbose_name=_("Special Courses"),
        related_name="landing_special_courses",
        blank=True,
    )

    seminars = models.ManyToManyField(
        "base.Banner",
        verbose_name=_("Seminars"),
        related_name="landings_seminars",
        blank=True,
    )

    seminar_banners = models.ManyToManyField(
        "base.Banner",
        verbose_name=_("Seminar Banners"),
        related_name="landings_as_seminars",
        blank=True,
    )
    we_are_with_you_banners = models.ManyToManyField(
        "base.Banner",
        verbose_name=_("We Are With You Banners"),
        related_name="landings_as_we_are_with_you",
        blank=True,
    )

    updated_at = models.DateTimeField(verbose_name=_("Updated At"), auto_now=True)
    updated_by = models.ForeignKey("account.User", verbose_name=_("Updated By"), on_delete=models.CASCADE)
