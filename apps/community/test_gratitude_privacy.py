"""Serializer-level regression tests using synthetic, non-database records."""
from types import SimpleNamespace

from django.test import SimpleTestCase
from django.utils import timezone

from .serializers import (
    GratitudePostCreateSerializer,
    GratitudePostSerializer,
    GratitudeReplySerializer,
)


class GratitudePrivacyTests(SimpleTestCase):
    def test_public_post_reply_and_raw_alias_never_reveal_account_phone(self):
        user = SimpleNamespace(first_name="", last_name="", username="09123456789")
        post = SimpleNamespace(
            id=1, user=user, text="test", audio=None, is_anonymous=False,
            display_name="09123456789", category=None, likes_count=0,
            dislikes_count=0, reposts_count=0, replies_count=0,
            is_approved=True, created_at=timezone.now(),
        )
        serializer = GratitudePostSerializer(post)
        self.assertEqual(serializer.data["user_name"], "کاربر")
        self.assertEqual(serializer.data["display_name"], "")
        self.assertNotIn("09123456789", str(serializer.data))
        post.is_anonymous = True
        self.assertEqual(GratitudePostSerializer(post).data["user_name"], "کاربر ناشناس")
        self.assertNotIn("09123456789", str(GratitudePostSerializer(post).data))
        post.display_name = "همراه نور"
        self.assertEqual(GratitudePostSerializer(post).data["user_name"], "همراه نور")
        reply = SimpleNamespace(
            id=1, user=user, content="test", is_approved=True, created_at=timezone.now(),
        )
        self.assertEqual(GratitudeReplySerializer(reply).data["user_name"], "کاربر")
        user.first_name = "علی"
        self.assertEqual(GratitudeReplySerializer(reply).data["user_name"], "علی")
        self.assertEqual(GratitudePostCreateSerializer().validate_display_name("۰۹۱۲۳۴۵۶۷۸۹"), "")
