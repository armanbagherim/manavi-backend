import ipaddress
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.models import BaseModel


class AppRelease(BaseModel):
    """An explicitly published Android app version and its verified download links."""

    version_code = models.PositiveIntegerField(unique=True, verbose_name=_("\u06a9\u062f \u0646\u0633\u062e\u0647"))
    version_name = models.CharField(max_length=32, verbose_name=_("\u0646\u0627\u0645 \u0646\u0633\u062e\u0647"))
    changelog = models.JSONField(
        default=list,
        verbose_name=_("\u062a\u063a\u06cc\u06cc\u0631\u0627\u062a \u0627\u06cc\u0646 \u0646\u0633\u062e\u0647"),
        help_text=_("Enter a JSON list of short Persian change notes."),
    )
    mandatory = models.BooleanField(
        default=False,
        verbose_name=_(
            "\u0628\u0647\u200c\u0631\u0648\u0632\u0631\u0633\u0627\u0646\u06cc \u0627\u062c\u0628\u0627\u0631\u06cc"
        ),
        help_text=_("Users below this version must update before continuing."),
    )
    published = models.BooleanField(
        default=False,
        verbose_name=_("\u0646\u0645\u0627\u06cc\u0634 \u0628\u0631\u0627\u06cc \u06a9\u0627\u0631\u0628\u0631\u0627\u0646"),
        help_text=_("Keep off until the APK is uploaded and every supplied link is verified."),
    )
    released_at = models.DateTimeField(
        null=True, blank=True, editable=False, verbose_name=_("\u0632\u0645\u0627\u0646 \u0627\u0646\u062a\u0634\u0627\u0631")
    )
    bazaar_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_(
            "\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u06a9\u0627\u0641\u0647\u200c\u0628\u0627\u0632\u0627\u0631"
        ),
    )
    myket_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_("\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u0645\u0627\u06cc\u06a9\u062a"),
    )
    direct_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name=_(
            "\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u0645\u0633\u062a\u0642\u06cc\u0645 APK"
        ),
    )

    class Meta:
        ordering = ("-version_code",)
        verbose_name = _("\u0646\u0633\u062e\u0647 \u0627\u067e")
        verbose_name_plural = _("\u0646\u0633\u062e\u0647\u200c\u0647\u0627\u06cc \u0627\u067e")

    def clean(self):
        super().clean()
        errors = {}
        if self.version_code is not None and self.version_code <= 0:
            errors["version_code"] = _("Version code must be greater than zero.")
        if not (self.version_name or "").strip():
            errors["version_name"] = _("Version name cannot be empty.")
        if not isinstance(self.changelog, list):
            errors["changelog"] = _("Changes must be a list of text items.")
        elif len(self.changelog) > 30:
            errors["changelog"] = _("Keep the change history to 30 items or fewer.")
        elif any(not isinstance(item, str) or not item.strip() or len(item.strip()) > 240 for item in self.changelog):
            errors["changelog"] = _("Every change note must be non-empty text of at most 240 characters.")
        else:
            self.changelog = [item.strip() for item in self.changelog]
            if self.published and not self.changelog:
                errors["changelog"] = _("Add at least one change note before publishing.")

        link_fields = ("bazaar_url", "myket_url", "direct_url")
        configured_links = []
        for field in link_fields:
            value = (getattr(self, field) or "").strip()
            if not value:
                continue
            try:
                parts = urlsplit(value)
                hostname = (parts.hostname or "").lower().rstrip(".")
                has_port = parts.port is not None
            except ValueError:
                errors[field] = _("Enter a valid HTTPS link.")
                continue
            if (
                parts.scheme.lower() != "https"
                or not hostname
                or parts.username
                or parts.password
                or has_port
                or parts.query
                or parts.fragment
            ):
                errors[field] = _("Use an HTTPS link without credentials, a custom port, query, or fragment.")
                continue
            if field == "bazaar_url":
                allowed = hostname == "cafebazaar.ir" or hostname.endswith(".cafebazaar.ir")
                if not allowed:
                    errors[field] = _("Use the official cafebazaar.ir domain.")
                    continue
            elif field == "myket_url":
                allowed = hostname == "myket.ir" or hostname.endswith(".myket.ir")
                if not allowed:
                    errors[field] = _("Use the official myket.ir domain.")
                    continue
            else:
                try:
                    address = ipaddress.ip_address(hostname)
                except ValueError:
                    address = None
                if address and not address.is_global:
                    errors[field] = _("Direct downloads must use a public HTTPS host, not a local or private IP.")
                    continue
                if not parts.path.lower().endswith(".apk"):
                    errors[field] = _("The direct download link must point to an APK file.")
                    continue
                allowed_hosts = getattr(
                    settings,
                    "APP_UPDATE_ALLOWED_HOSTS",
                    ("alirezaabdi.com", "api.alirezaabdi.com"),
                )
                if isinstance(allowed_hosts, str):
                    allowed_hosts = tuple(host.strip().lower() for host in allowed_hosts.split(",") if host.strip())
                allowed = any(hostname == host or hostname.endswith("." + host) for host in allowed_hosts)
                if not allowed:
                    errors[field] = _("Direct downloads must use an approved public download host.")
                    continue
                if (
                    hostname in {"localhost", "localhost.localdomain"}
                    or hostname.endswith((".localhost", ".local", ".internal", ".test", ".invalid"))
                    or "." not in hostname
                ):
                    errors[field] = _("Direct downloads must use a public HTTPS host, not localhost or a private network.")
                    continue
            configured_links.append(value)
        if self.published and not configured_links:
            errors["published"] = _("Add at least one verified Bazaar, Myket, or direct APK link before publishing.")
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.published and self.released_at is None:
            self.released_at = timezone.now()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.version_name} ({self.version_code})"


class AppReleaseSettings(models.Model):
    """Small singleton controlling whether the download landing page is public."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    landing_enabled = models.BooleanField(
        default=False,
        verbose_name=_(
            "\u0646\u0645\u0627\u06cc\u0634 \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e"
        ),
        help_text=_("Off by default. Turn on only after the web landing page is ready for public visitors."),
    )
    updated_at = models.DateTimeField(
        auto_now=True, verbose_name=_("\u0622\u062e\u0631\u06cc\u0646 \u062a\u063a\u06cc\u06cc\u0631")
    )

    class Meta:
        verbose_name = _(
            "\u062a\u0646\u0638\u06cc\u0645\u0627\u062a \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e"
        )
        verbose_name_plural = _(
            "\u062a\u0646\u0638\u06cc\u0645\u0627\u062a \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e"
        )

    def save(self, *args, **kwargs):
        self.pk = 1
        if self._state.adding and type(self).objects.filter(pk=1).exists():
            self.updated_at = timezone.now()
            type(self).objects.filter(pk=1).update(
                landing_enabled=self.landing_enabled,
                updated_at=self.updated_at,
            )
            self._state.adding = False
            return
        return super().save(*args, **kwargs)

    def __str__(self):
        return _("\u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e")
