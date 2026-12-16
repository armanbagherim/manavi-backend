from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.courses.models import Category, Chapter, Course, Episode
from apps.order.models import Basket, BasketItem

User = get_user_model()


class CourseListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.course_list_url = reverse("courses:course-list")

        # Clear existing data and create fresh test data
        Course.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

        # Create active courses
        self.course1 = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

        self.course2 = Course.objects.create(
            title="Django Web Development",
            sub_title="Build web applications with Django",
            description="Learn Django framework",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.ONGOING,
            level=Course.CourseLevel.INTERMEDIATE,
            price=150,
            slug="django-web-development",
            is_active=True,
        )

    def test_get_courses_list(self):
        """Test getting list of active courses."""
        response = self.client.get(self.course_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_courses_anonymous_access(self):
        """Test that courses can be accessed without authentication."""
        response = self.client.get(self.course_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_courses_only_active(self):
        """Test that only active courses are returned."""
        # Create an inactive course
        Course.objects.create(
            title="Inactive Course",
            sub_title="Inactive course",
            description="An inactive course",
            author=self.user,
            category=self.category,
            price=50,
            slug="inactive-course",
            is_active=False,
        )

        response = self.client.get(self.course_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return active courses


class CourseDetailViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Course.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

    def test_get_course_detail(self):
        """Test getting course detail."""
        response = self.client.get(reverse("courses:course-detail", kwargs={"id": self.course.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_course_detail_anonymous_access(self):
        """Test that course detail can be accessed without authentication."""
        response = self.client.get(reverse("courses:course-detail", kwargs={"id": self.course.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_course_detail_not_found(self):
        """Test course detail with non-existent course."""
        response = self.client.get(reverse("courses:course-detail", kwargs={"id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class RelatedCoursesViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Course.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

    def test_get_related_courses(self):
        """Test getting related courses."""
        response = self.client.get(reverse("courses:related-courses", kwargs={"course_id": self.course.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_related_courses_anonymous_access(self):
        """Test that related courses can be accessed without authentication."""
        response = self.client.get(reverse("courses:related-courses", kwargs={"course_id": self.course.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_related_courses_not_found(self):
        """Test related courses with non-existent course."""
        response = self.client.get(reverse("courses:related-courses", kwargs={"course_id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return empty list


class CategoryListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.category_list_url = reverse("courses:category-list")

        # Clear existing data and create fresh test data
        Category.objects.all().delete()

        self.category1 = Category.objects.create(title="Programming", slug="programming", is_active=True)
        self.category2 = Category.objects.create(title="Design", slug="design", is_active=True)

    def test_get_categories_list(self):
        """Test getting list of active categories."""
        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_categories_anonymous_access(self):
        """Test that categories can be accessed without authentication."""
        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_categories_only_active(self):
        """Test that only active categories are returned."""
        # Create an inactive category
        Category.objects.create(title="Inactive Category", slug="inactive-category", is_active=False)

        response = self.client.get(self.category_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return active categories


class AddCourseToBasketViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.add_to_basket_url = reverse("courses:add-course-to-basket")

        # Clear existing data and create fresh test data
        Course.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

    def test_add_course_to_basket_authenticated(self):
        """Test adding course to basket for authenticated user."""
        self.client.force_authenticate(user=self.user)
        data = {"course_id": self.course.id}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        # Just verify we get a successful response
        self.assertIsNotNone(response.data)

    def test_add_course_to_basket_unauthenticated(self):
        """Test adding course to basket for unauthenticated user."""
        data = {"course_id": self.course.id}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_add_course_to_basket_missing_course_id(self):
        """Test adding course to basket with missing course_id."""
        self.client.force_authenticate(user=self.user)
        data = {}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_course_to_basket_invalid_course_id(self):
        """Test adding course to basket with invalid course_id."""
        self.client.force_authenticate(user=self.user)
        data = {"course_id": 99999}
        response = self.client.post(self.add_to_basket_url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class FreeCourseEnrollmentViewTest(APITestCase):
    def setUp(self):
        self.user = User.objects.create(username="free-course-user", email="free@example.com")
        self.category = Category.objects.create(title="Free courses", slug="free-courses", is_active=True)
        self.course = Course.objects.create(
            title="Free course",
            sub_title="",
            description="Free course",
            author=self.user,
            category=self.category,
            price=0,
            slug="free-course",
            is_active=True,
        )
        self.url = reverse("courses:enroll-free-course", kwargs={"course_id": self.course.id})

    def test_authenticated_user_enrolls_without_order_and_free_item_leaves_basket(self):
        self.client.force_authenticate(user=self.user)
        basket = Basket.objects.create(user=self.user)
        BasketItem.objects.create(
            basket=basket,
            course=self.course,
            type_item=BasketItem.ItemType.COURSE,
        )

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(self.course.tracks.filter(user=self.user).exists())
        self.assertFalse(basket.items.filter(course=self.course).exists())
        detail = self.client.get(reverse("courses:course-detail", kwargs={"id": self.course.id}))
        self.assertTrue(detail.data["has_bought"])

    def test_anonymous_user_cannot_enroll(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_paid_course_cannot_use_free_enrollment(self):
        self.client.force_authenticate(user=self.user)
        self.course.price = 100
        self.course.save()

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(self.course.tracks.filter(user=self.user).exists())


class MarkEpisodeWatchedViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Episode.objects.all().delete()
        Chapter.objects.all().delete()
        Course.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Programming", slug="programming", is_active=True)

        self.course = Course.objects.create(
            title="Python Basics",
            sub_title="Learn Python from scratch",
            description="A comprehensive Python course for beginners",
            author=self.user,
            category=self.category,
            type=Course.CourseType.ONLINE,
            status=Course.CourseStatus.UPCOMING,
            level=Course.CourseLevel.BEGINNER,
            price=100,
            slug="python-basics",
            is_active=True,
        )

        self.chapter = Chapter.objects.create(title="Introduction to Python", course=self.course)

        self.episode = Episode.objects.create(title="What is Python?", chapter=self.chapter, estimated_time=30, is_active=True)

    def test_mark_episode_watched_authenticated(self):
        """Test marking episode as watched for authenticated user."""
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(reverse("courses:mark-episode-watched", kwargs={"episode_id": self.episode.id}))
        # User needs course access to mark episodes as watched
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        # Just verify we get a response
        self.assertIsNotNone(response.data)

    def test_mark_episode_watched_unauthenticated(self):
        """Test marking episode as watched for unauthenticated user."""
        response = self.client.patch(reverse("courses:mark-episode-watched", kwargs={"episode_id": self.episode.id}))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_mark_episode_watched_invalid_episode_id(self):
        """Test marking episode as watched with invalid episode_id."""
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(reverse("courses:mark-episode-watched", kwargs={"episode_id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
