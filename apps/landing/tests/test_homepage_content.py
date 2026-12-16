from datetime import timedelta

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from django.utils import timezone

from apps.landing.models import Landing
from apps.landing.serializers import LandingSerializer


class HomepageContentTests(SimpleTestCase):
    def test_prayer_audio_rejects_non_audio_extensions(self):
        field = Landing._meta.get_field("hero_audio")
        field.clean(SimpleUploadedFile("prayer.mp3", b"audio"), Landing())
        with self.assertRaises(ValidationError):
            field.clean(SimpleUploadedFile("prayer.svg", b"<svg/>"), Landing())

    def test_announcement_respects_schedule_and_status(self):
        landing = Landing(announcement_message="خبر", announcement_is_active=True)
        now = timezone.now()
        self.assertEqual(LandingSerializer().get_announcement(landing)["message"], "خبر")
        landing.announcement_starts_at = now + timedelta(hours=1)
        self.assertIsNone(LandingSerializer().get_announcement(landing))
        landing.announcement_starts_at = now - timedelta(hours=1)
        landing.announcement_ends_at = now - timedelta(minutes=1)
        self.assertIsNone(LandingSerializer().get_announcement(landing))
        landing.announcement_ends_at = None
        landing.announcement_is_active = False
        self.assertIsNone(LandingSerializer().get_announcement(landing))

    def test_links_and_date_range_are_validated(self):
        landing = Landing(announcement_link_label="خبر", announcement_link_url="javascript:alert(1)")
        with self.assertRaises(ValidationError):
            landing.clean()
        landing.announcement_link_url = "/news"
        landing.announcement_starts_at = timezone.now()
        landing.announcement_ends_at = landing.announcement_starts_at - timedelta(seconds=1)
        with self.assertRaises(ValidationError):
            landing.clean()
