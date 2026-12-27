from django.db import migrations, models
from django.utils import timezone


def seed_private_app_release(apps, schema_editor):
    Settings = apps.get_model("landing", "AppReleaseSettings")
    Release = apps.get_model("landing", "AppRelease")
    Settings.objects.get_or_create(pk=1, defaults={"landing_enabled": False})
    # The first candidate remains a private draft: no storefront or file URL is fabricated.
    Release.objects.get_or_create(
        version_code=3,
        defaults={
            "version_name": "1.0.0",
            "changelog": [
                "\u062e\u0627\u0646\u0647\u0654 \u0628\u0631\u0646\u0627\u0645\u0647 \u0648 \u062f\u0633\u062a\u0631\u0633\u06cc \u0633\u0627\u062f\u0647\u200c\u062a\u0631 \u0628\u0647 \u062f\u0648\u0631\u0647\u200c\u0647\u0627",
                "\u067e\u062e\u0634 \u0645\u062d\u062a\u0648\u0627 \u0648 \u0627\u062f\u0627\u0645\u0647\u200c\u062f\u0627\u062f\u0646 \u0627\u0632 \u0622\u062e\u0631\u06cc\u0646 \u0645\u0648\u0642\u0639\u06cc\u062a",
                "\u0645\u062f\u06cc\u0631\u06cc\u062a \u062f\u0627\u0646\u0644\u0648\u062f\u0647\u0627\u06cc \u0622\u0641\u0644\u0627\u06cc\u0646",
                "\u062e\u0631\u06cc\u062f \u0622\u0646\u0644\u0627\u06cc\u0646 \u0648 \u067e\u06cc\u06af\u06cc\u0631\u06cc \u0633\u0641\u0627\u0631\u0634\u200c\u0647\u0627",
                "\u0646\u0645\u0627\u06cc\u0634 \u0631\u0648\u06cc\u062f\u0627\u062f\u0647\u0627 \u0648 \u062b\u0628\u062a\u200c\u0646\u0627\u0645",
                "\u0622\u0645\u0627\u062f\u0647\u200c\u0633\u0627\u0632\u06cc \u0632\u06cc\u0631\u0633\u0627\u062e\u062a \u0627\u0639\u0644\u0627\u0646 \u0646\u0633\u062e\u0647 \u0648 \u0646\u0645\u0627\u06cc\u0634 \u062a\u063a\u06cc\u06cc\u0631\u0627\u062a",
            ],
            "mandatory": False,
            "published": False,
            "released_at": None,
            "bazaar_url": "",
            "myket_url": "",
            "direct_url": "",
            "created_at": timezone.now(),
        },
    )


class Migration(migrations.Migration):
    dependencies = [("landing", "0027_landing_support_card")]

    operations = [
        migrations.CreateModel(
            name="AppRelease",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True, null=True, verbose_name="Created At")),
                (
                    "version_code",
                    models.PositiveIntegerField(unique=True, verbose_name="\u06a9\u062f \u0646\u0633\u062e\u0647"),
                ),
                ("version_name", models.CharField(max_length=32, verbose_name="\u0646\u0627\u0645 \u0646\u0633\u062e\u0647")),
                (
                    "changelog",
                    models.JSONField(
                        default=list,
                        help_text="Enter a JSON list of short Persian change notes.",
                        verbose_name="\u062a\u063a\u06cc\u06cc\u0631\u0627\u062a \u0627\u06cc\u0646 \u0646\u0633\u062e\u0647",
                    ),
                ),
                (
                    "mandatory",
                    models.BooleanField(
                        default=False,
                        help_text="Users below this version must update before continuing.",
                        verbose_name="\u0628\u0647\u200c\u0631\u0648\u0632\u0631\u0633\u0627\u0646\u06cc \u0627\u062c\u0628\u0627\u0631\u06cc",
                    ),
                ),
                (
                    "published",
                    models.BooleanField(
                        default=False,
                        help_text="Keep off until the APK is uploaded and every supplied link is verified.",
                        verbose_name="\u0646\u0645\u0627\u06cc\u0634 \u0628\u0631\u0627\u06cc \u06a9\u0627\u0631\u0628\u0631\u0627\u0646",
                    ),
                ),
                (
                    "released_at",
                    models.DateTimeField(
                        blank=True,
                        editable=False,
                        null=True,
                        verbose_name="\u0632\u0645\u0627\u0646 \u0627\u0646\u062a\u0634\u0627\u0631",
                    ),
                ),
                (
                    "bazaar_url",
                    models.URLField(
                        blank=True,
                        max_length=500,
                        verbose_name="\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u06a9\u0627\u0641\u0647\u200c\u0628\u0627\u0632\u0627\u0631",
                    ),
                ),
                (
                    "myket_url",
                    models.URLField(
                        blank=True,
                        max_length=500,
                        verbose_name="\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u0645\u0627\u06cc\u06a9\u062a",
                    ),
                ),
                (
                    "direct_url",
                    models.URLField(
                        blank=True,
                        max_length=500,
                        verbose_name="\u0644\u06cc\u0646\u06a9 \u062f\u0627\u0646\u0644\u0648\u062f \u0645\u0633\u062a\u0642\u06cc\u0645 APK",
                    ),
                ),
            ],
            options={
                "verbose_name": "\u0646\u0633\u062e\u0647 \u0627\u067e",
                "verbose_name_plural": "\u0646\u0633\u062e\u0647\u200c\u0647\u0627\u06cc \u0627\u067e",
                "ordering": ("-version_code",),
            },
        ),
        migrations.CreateModel(
            name="AppReleaseSettings",
            fields=[
                ("id", models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
                (
                    "landing_enabled",
                    models.BooleanField(
                        default=False,
                        help_text="Off by default. Turn on only after the web landing page is ready for public visitors.",
                        verbose_name="\u0646\u0645\u0627\u06cc\u0634 \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e",
                    ),
                ),
                (
                    "updated_at",
                    models.DateTimeField(
                        auto_now=True, verbose_name="\u0622\u062e\u0631\u06cc\u0646 \u062a\u063a\u06cc\u06cc\u0631"
                    ),
                ),
            ],
            options={
                "verbose_name": "\u062a\u0646\u0638\u06cc\u0645\u0627\u062a \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e",
                "verbose_name_plural": "\u062a\u0646\u0638\u06cc\u0645\u0627\u062a \u0635\u0641\u062d\u0647 \u062f\u0627\u0646\u0644\u0648\u062f \u0627\u067e",
            },
        ),
        migrations.RunPython(seed_private_app_release, migrations.RunPython.noop),
    ]
