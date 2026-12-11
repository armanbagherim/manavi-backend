from django.db import models
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class UserReviewPage(BaseModel):
    hero_image = models.ImageField(
        upload_to="landing/user-review/hero/",
        verbose_name=_("Hero Image"),
        null=True,
        blank=True,
    )
    hero_image_mobile = models.ImageField(
        upload_to="landing/user-review/hero-mobile/",
        verbose_name=_("Hero Image Mobile"),
        null=True,
        blank=True,
    )
    update_at = models.DateTimeField(verbose_name=_("Updated At"), auto_now=True)
    updated_by = models.ForeignKey(
        "account.User", verbose_name=_("Updated By"), on_delete=models.CASCADE
    )

    class Meta:
        verbose_name = _("User Review Page")
        verbose_name_plural = _("User Review Page")

    def __str__(self):
        return "User Review Page"
