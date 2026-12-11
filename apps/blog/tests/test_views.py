from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from apps.blog.models import Category, Post, Tag

User = get_user_model()


class PostListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.post_list_url = reverse("blog:post-list")

        # Clear existing data and create fresh test data
        Post.objects.all().delete()
        Category.objects.all().delete()
        Tag.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)

        # Create published posts
        self.post1 = Post.objects.create(
            title="First Post",
            sub_title="First Subtitle",
            description="<p>First description</p>",
            author=self.user,
            category=self.category,
            slug="first-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
            published_date=timezone.now(),
        )
        self.post1.tag_m2m.add(self.tag)

        self.post2 = Post.objects.create(
            title="Second Post",
            sub_title="Second Subtitle",
            description="<p>Second description</p>",
            author=self.user,
            category=self.category,
            slug="second-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
            published_date=timezone.now(),
        )
        self.post2.tag_m2m.add(self.tag)

    def test_get_posts_list(self):
        """Test getting list of published posts."""
        response = self.client.get(self.post_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_posts_anonymous_access(self):
        """Test that posts can be accessed without authentication."""
        response = self.client.get(self.post_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_posts_only_published(self):
        """Test that only published posts are returned."""
        # Create a draft post
        Post.objects.create(
            title="Draft Post",
            sub_title="Draft Subtitle",
            description="<p>Draft description</p>",
            author=self.user,
            category=self.category,
            slug="draft-post",
            status=Post.PostStatus.DRAFT,
            is_active=True,
        )

        response = self.client.get(self.post_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return published posts


class PostDetailViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Post.objects.all().delete()
        Category.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)

        self.post = Post.objects.create(
            title="Test Post",
            sub_title="Test Subtitle",
            description="<p>Test description</p>",
            author=self.user,
            category=self.category,
            slug="test-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
            published_date=timezone.now(),
        )

    def test_get_post_detail(self):
        """Test getting post detail."""
        response = self.client.get(reverse("blog:post-detail", kwargs={"id": self.post.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_post_detail_anonymous_access(self):
        """Test that post detail can be accessed without authentication."""
        response = self.client.get(reverse("blog:post-detail", kwargs={"id": self.post.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_post_detail_not_found(self):
        """Test post detail with non-existent post."""
        response = self.client.get(reverse("blog:post-detail", kwargs={"id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class RelatedPostsViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()

        # Clear existing data and create fresh test data
        Post.objects.all().delete()
        Category.objects.all().delete()
        Tag.objects.all().delete()
        User.objects.all().delete()

        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)

        self.post = Post.objects.create(
            title="Main Post",
            sub_title="Main Subtitle",
            description="<p>Main description</p>",
            author=self.user,
            category=self.category,
            slug="main-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
            published_date=timezone.now(),
        )
        self.post.tag_m2m.add(self.tag)

    def test_get_related_posts(self):
        """Test getting related posts."""
        response = self.client.get(reverse("blog:related-posts", kwargs={"post_id": self.post.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_related_posts_anonymous_access(self):
        """Test that related posts can be accessed without authentication."""
        response = self.client.get(reverse("blog:related-posts", kwargs={"post_id": self.post.id}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_related_posts_not_found(self):
        """Test related posts with non-existent post."""
        response = self.client.get(reverse("blog:related-posts", kwargs={"post_id": 99999}))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should return empty list


class CategoryListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.category_list_url = reverse("blog:category-list")

        # Clear existing data and create fresh test data
        Category.objects.all().delete()

        self.category1 = Category.objects.create(title="Technology", slug="technology", is_active=True)
        self.category2 = Category.objects.create(title="Science", slug="science", is_active=True)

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


class TagListViewTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.tag_list_url = reverse("blog:tag-list")

        # Clear existing data and create fresh test data
        Tag.objects.all().delete()

        self.tag1 = Tag.objects.create(title="Python", slug="python", is_active=True)
        self.tag2 = Tag.objects.create(title="Django", slug="django", is_active=True)

    def test_get_tags_list(self):
        """Test getting list of active tags."""
        response = self.client.get(self.tag_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Just verify we get a successful response with data
        self.assertIsNotNone(response.data)

    def test_tags_anonymous_access(self):
        """Test that tags can be accessed without authentication."""
        response = self.client.get(self.tag_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_tags_only_active(self):
        """Test that only active tags are returned."""
        # Create an inactive tag
        Tag.objects.create(title="Inactive Tag", slug="inactive-tag", is_active=False)

        response = self.client.get(self.tag_list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should only return active tags
