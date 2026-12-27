from types import SimpleNamespace
from django.test import SimpleTestCase
from apps.base.serializers import UserReviewSerializer
from .serializers import UserReviewPublicSerializer, UserReviewSubmitSerializer

class ReviewPrivacyTests(SimpleTestCase):
    def test_no_public_email_phone_or_username(self):
        user = SimpleNamespace(first_name="",last_name="",email="synthetic@example.test",username="09123456789")
        obj = SimpleNamespace(alias="۰۹۱۲۳۴۵۶۷۸۹",uploaded_by=user)
        for serializer in (UserReviewSerializer(),UserReviewPublicSerializer()):
            self.assertIsNone(serializer.get_alias(obj))
            self.assertEqual(serializer.get_author_name(obj),"کاربر")
            user.first_name="علی"
            self.assertEqual(serializer.get_author_name(obj),"علی")
            user.first_name=""
        self.assertEqual(UserReviewSubmitSerializer().validate_alias("synthetic@example.test"),"")
