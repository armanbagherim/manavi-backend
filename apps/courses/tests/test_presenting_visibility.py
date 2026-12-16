from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.courses.serializers import CourseDetailSerializer


class PresentingVisibilityTests(SimpleTestCase):
    def test_guest_sees_join_availability_but_not_private_url(self):
        course = SimpleNamespace(presenting_url="https://example.com/room", is_free=False)
        request = SimpleNamespace(user=SimpleNamespace(is_authenticated=False))
        serializer = CourseDetailSerializer(context={"request": request})
        self.assertTrue(serializer.get_has_presenting(course))
        self.assertIsNone(serializer.get_presenting_url(course))

    def test_authorized_user_keeps_existing_link(self):
        course = SimpleNamespace(presenting_url="https://example.com/room", is_free=True)
        user = SimpleNamespace(is_authenticated=True)
        serializer = CourseDetailSerializer(context={"request": SimpleNamespace(user=user)})
        self.assertEqual(serializer.get_presenting_url(course), course.presenting_url)

    def test_course_without_a_meeting_has_no_join_action(self):
        self.assertFalse(CourseDetailSerializer().get_has_presenting(SimpleNamespace(presenting_url="")))
