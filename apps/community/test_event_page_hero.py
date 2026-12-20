from django.test import TestCase
from rest_framework.test import APIClient

from .models import EventPageHero


class EventPageHeroTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        EventPageHero.objects.update(is_visible=False)

    def test_missing_hero_returns_404(self):
        response = self.client.get("/api/v1/community/event-page-hero/")
        self.assertEqual(response.status_code, 404)

    def test_visible_hero_is_returned(self):
        EventPageHero.objects.create(
            title="هم‌نوا شوید",
            description="توضیح همایش‌ها",
            is_visible=True,
        )
        response = self.client.get("/api/v1/community/event-page-hero/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "هم‌نوا شوید")
        self.assertIsNone(response.data["image_url"])

    def test_hidden_hero_is_not_returned(self):
        EventPageHero.objects.create(title="Hidden", is_visible=False)
        response = self.client.get("/api/v1/community/event-page-hero/")
        self.assertEqual(response.status_code, 404)
