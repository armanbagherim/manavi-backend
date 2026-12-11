from django.test import TestCase
from rest_framework.test import APIRequestFactory

from .models import RadioPost, RadioPostAudio
from .views import RadioPostViewSet


class RadioPostTests(TestCase):
    def test_only_published_posts_and_audio_are_visible(self):
        published = RadioPost.objects.create(title="منتشرشده", content="<p>متن نوشته</p>", is_published=True)
        RadioPost.objects.create(title="پیش‌نویس", content="متن", is_published=False)
        RadioPostAudio.objects.create(post=published, title="صدا", audio="radio/posts/audio/test.mp3")
        factory = APIRequestFactory()
        response = RadioPostViewSet.as_view({"get": "list"})(factory.get("/"))
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["summary"], "متن نوشته")
        self.assertEqual(len(response.data["results"][0]["audios"]), 1)
        response = RadioPostViewSet.as_view({"get": "retrieve"})(factory.get("/"), pk=published.pk)
        self.assertEqual(response.status_code, 200)
