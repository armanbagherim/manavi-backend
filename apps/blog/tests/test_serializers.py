from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APITestCase

from apps.blog.models import Category, Post, Tag
from apps.blog.serializers import (
    CategorySerializer,
    PostDetailSerializer,
    PostListSerializer,
    TagSerializer,
)

User = get_user_model()


class CategorySerializerTest(TestCase):
    def setUp(self):
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)

    def test_category_serializer_valid_data(self):
        """Test CategorySerializer with valid data."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertEqual(data["id"], self.category.id)
        self.assertEqual(data["title"], "Technology")
        self.assertEqual(data["slug"], "technology")
        self.assertTrue(data["is_active"])
        self.assertIn("posts_count", data)

    def test_category_serializer_fields(self):
        """Test CategorySerializer field structure."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("slug", data)
        self.assertIn("is_active", data)
        self.assertIn("posts_count", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["slug"], str)
        self.assertIsInstance(data["is_active"], bool)
        self.assertIsInstance(data["posts_count"], int)

    def test_category_serializer_readonly_fields(self):
        """Test CategorySerializer readonly fields."""
        serializer = CategorySerializer(self.category)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("posts_count", data)

    def test_category_serializer_posts_count(self):
        """Test CategorySerializer posts_count method."""
        # Create a user and post to test posts_count
        user = User.objects.create(username="testuser", email="test@example.com")
        post = Post.objects.create(
            title="Test Post",
            sub_title="Test Subtitle",
            description="<p>Test description</p>",
            author=user,
            category=self.category,
            slug="test-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
        )

        serializer = CategorySerializer(self.category)
        data = serializer.data

        # Should return count of active posts in this category
        self.assertEqual(data["posts_count"], 1)


class TagSerializerTest(TestCase):
    def setUp(self):
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)

    def test_tag_serializer_valid_data(self):
        """Test TagSerializer with valid data."""
        serializer = TagSerializer(self.tag)
        data = serializer.data

        self.assertEqual(data["id"], self.tag.id)
        self.assertEqual(data["title"], "Python")
        self.assertEqual(data["slug"], "python")
        self.assertTrue(data["is_active"])
        self.assertIn("posts_count", data)

    def test_tag_serializer_fields(self):
        """Test TagSerializer field structure."""
        serializer = TagSerializer(self.tag)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("slug", data)
        self.assertIn("is_active", data)
        self.assertIn("posts_count", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["slug"], str)
        self.assertIsInstance(data["is_active"], bool)
        self.assertIsInstance(data["posts_count"], int)

    def test_tag_serializer_readonly_fields(self):
        """Test TagSerializer readonly fields."""
        serializer = TagSerializer(self.tag)
        data = serializer.data

        # These fields should be read-only
        self.assertIn("id", data)
        self.assertIn("posts_count", data)

    def test_tag_serializer_posts_count(self):
        """Test TagSerializer posts_count method."""
        # Create a user, category, and post to test posts_count
        user = User.objects.create(username="testuser", email="test@example.com")
        category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        post = Post.objects.create(
            title="Test Post",
            sub_title="Test Subtitle",
            description="<p>Test description</p>",
            author=user,
            category=category,
            slug="test-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
        )
        post.tag_m2m.add(self.tag)

        serializer = TagSerializer(self.tag)
        data = serializer.data

        # Should return count of active posts with this tag
        self.assertEqual(data["posts_count"], 1)


class PostListSerializerTest(TestCase):
    def setUp(self):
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
        )

    def test_post_list_serializer_valid_data(self):
        """Test PostListSerializer with valid data."""
        serializer = PostListSerializer(self.post)
        data = serializer.data

        self.assertEqual(data["id"], self.post.id)
        self.assertEqual(data["title"], "Test Post")
        self.assertEqual(data["sub_title"], "Test Subtitle")
        # Slug might be auto-generated with numbers, so just check it starts with expected value
        self.assertTrue(data["slug"].startswith("test-post"))
        self.assertIn("image_url", data)
        self.assertIn("author", data)
        self.assertIn("published_date", data)
        self.assertIn("is_favorite", data)

    def test_post_list_serializer_fields(self):
        """Test PostListSerializer field structure."""
        serializer = PostListSerializer(self.post)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("slug", data)
        self.assertIn("image_url", data)
        self.assertIn("author", data)
        self.assertIn("published_date", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["slug"], str)

    def test_post_list_serializer_author_data(self):
        """Test PostListSerializer author data."""
        serializer = PostListSerializer(self.post)
        data = serializer.data

        author_data = data["author"]
        self.assertEqual(author_data["id"], self.user.id)
        self.assertEqual(author_data["username"], "testuser")

    def test_post_list_serializer_is_favorite_unauthenticated(self):
        """Test PostListSerializer is_favorite for unauthenticated user."""
        serializer = PostListSerializer(self.post)
        data = serializer.data

        # Should return None for unauthenticated users
        self.assertIsNone(data["is_favorite"])


class PostDetailSerializerTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.category = Category.objects.create(title="Technology", slug="technology", is_active=True)
        self.tag = Tag.objects.create(title="Python", slug="python", is_active=True)
        self.post = Post.objects.create(
            title="Test Post",
            sub_title="Test Subtitle",
            description="<p>Test description</p>",
            author=self.user,
            category=self.category,
            slug="test-post",
            status=Post.PostStatus.PUBLISHED,
            is_active=True,
        )
        self.post.tag_m2m.add(self.tag)

    def test_post_detail_serializer_valid_data(self):
        """Test PostDetailSerializer with valid data."""
        serializer = PostDetailSerializer(self.post)
        data = serializer.data

        self.assertEqual(data["id"], self.post.id)
        self.assertEqual(data["title"], "Test Post")
        self.assertEqual(data["sub_title"], "Test Subtitle")
        self.assertEqual(data["description"], "<p>Test description</p>")
        # Slug might be auto-generated with numbers, so just check it starts with expected value
        self.assertTrue(data["slug"].startswith("test-post"))
        self.assertIn("image_url", data)
        self.assertIn("author", data)
        self.assertIn("category", data)
        self.assertIn("tags", data)
        self.assertIn("published_date", data)
        self.assertIn("is_favorite", data)

    def test_post_detail_serializer_fields(self):
        """Test PostDetailSerializer field structure."""
        serializer = PostDetailSerializer(self.post)
        data = serializer.data

        self.assertIn("id", data)
        self.assertIn("title", data)
        self.assertIn("sub_title", data)
        self.assertIn("description", data)
        self.assertIn("slug", data)
        self.assertIn("image_url", data)
        self.assertIn("author", data)
        self.assertIn("category", data)
        self.assertIn("tags", data)
        self.assertIn("published_date", data)
        self.assertIn("is_favorite", data)
        self.assertIsInstance(data["id"], int)
        self.assertIsInstance(data["title"], str)
        self.assertIsInstance(data["sub_title"], str)
        self.assertIsInstance(data["description"], str)
        self.assertIsInstance(data["slug"], str)

    def test_post_detail_serializer_category_data(self):
        """Test PostDetailSerializer category data."""
        serializer = PostDetailSerializer(self.post)
        data = serializer.data

        category_data = data["category"]
        self.assertEqual(category_data["id"], self.category.id)
        self.assertEqual(category_data["title"], "Technology")
        self.assertEqual(category_data["slug"], "technology")

    def test_post_detail_serializer_tags_data(self):
        """Test PostDetailSerializer tags data."""
        serializer = PostDetailSerializer(self.post)
        data = serializer.data

        tags_data = data["tags"]
        self.assertEqual(len(tags_data), 1)
        self.assertEqual(tags_data[0]["id"], self.tag.id)
        self.assertEqual(tags_data[0]["title"], "Python")
        self.assertEqual(tags_data[0]["slug"], "python")

    def test_post_detail_serializer_is_favorite_unauthenticated(self):
        """Test PostDetailSerializer is_favorite for unauthenticated user."""
        serializer = PostDetailSerializer(self.post)
        data = serializer.data

        # Should return None for unauthenticated users
        self.assertIsNone(data["is_favorite"])
