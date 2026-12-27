from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.landing.models import AppRelease, AppReleaseSettings


class AppReleaseManifestTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = reverse("app-release-manifest")

    def test_manifest_is_public_defaults_to_hidden_and_excludes_drafts(self):
        AppRelease.objects.create(
            version_code=31,
            version_name="1.0.0",
            changelog=["شروع نسخهٔ نخست"],
            published=False,
            direct_url="",
        )
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"landing_enabled": False, "releases": []})
        self.assertIn("no-store", response["Cache-Control"])

    def test_published_releases_include_complete_history_and_verified_channels(self):
        old = AppRelease.objects.create(
            version_code=31,
            version_name="1.0.0",
            changelog=["نسخهٔ نخست", "پخش دوره‌ها"],
            published=True,
            direct_url="https://downloads.alirezaabdi.com/app-31.apk",
        )
        new = AppRelease.objects.create(
            version_code=32,
            version_name="1.0.1",
            changelog=["بهبود پایداری"],
            mandatory=True,
            published=True,
            bazaar_url="https://cafebazaar.ir/app/com.manavi.mobile",
            myket_url="https://myket.ir/app/com.manavi.mobile",
        )
        AppRelease.objects.create(
            version_code=33,
            version_name="1.1.0",
            changelog=["پیش‌نویس"],
            published=False,
            direct_url="https://downloads.alirezaabdi.com/draft.apk",
        )
        AppReleaseSettings.objects.create(landing_enabled=True)

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["landing_enabled"])
        self.assertEqual([item["version_code"] for item in response.data["releases"]], [32, 31])
        self.assertEqual(response.data["releases"][0]["version_name"], new.version_name)
        self.assertTrue(response.data["releases"][0]["mandatory"])
        self.assertEqual(response.data["releases"][0]["downloads"]["bazaar"], new.bazaar_url)
        self.assertIsNone(response.data["releases"][0]["downloads"]["direct"])
        self.assertEqual(response.data["releases"][1]["changelog"], old.changelog)
        self.assertIsNotNone(response.data["releases"][1]["released_at"])

    def test_publishing_requires_change_notes_and_at_least_one_https_link(self):
        with self.assertRaises(ValidationError):
            AppRelease.objects.create(version_code=34, version_name="1.0.1", published=True, changelog=[], direct_url="")
        with self.assertRaises(ValidationError):
            AppRelease.objects.create(
                version_code=35,
                version_name="1.0.1",
                published=True,
                changelog=["تغییر"],
                direct_url="https://localhost/app.apk",
            )

    def test_settings_is_always_a_singleton(self):
        first = AppReleaseSettings.objects.create(landing_enabled=False)
        second = AppReleaseSettings.objects.create(landing_enabled=True)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(AppReleaseSettings.objects.count(), 1)
