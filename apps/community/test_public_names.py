from types import SimpleNamespace
from unittest import TestCase

from apps.base.public_names import public_name, public_user_name


class PublicNameTests(TestCase):
    def test_phone_and_email_never_exposed(self):
        for name in ("09123456789", "۰۹۱۲۳۴۵۶۷۸۹", "٠٩١٢٣٤٥٦٧٨٩",
                     "+98 912-345-6789", "علی (09123456789)", "example@example.test"):
            with self.subTest(name=name):
                self.assertEqual(public_name(name), "کاربر")
                self.assertEqual(public_name(name, ""), "")

    def test_name_and_private_username_fallback(self):
        self.assertEqual(public_name(" علی رضایی "), "علی رضایی")
        self.assertEqual(public_name("همراه نور ۲"), "همراه نور ۲")
        anonymous = SimpleNamespace(first_name="", last_name="", username="09123456789")
        self.assertEqual(public_user_name(anonymous), "کاربر")
        anonymous.first_name = "علی"
        self.assertEqual(public_user_name(anonymous), "علی")
