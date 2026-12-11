from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.messaging.models import UserDevice, UserMessage

User = get_user_model()


class UserMessageViewTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)

        # Create test messages
        self.message1 = UserMessage.objects.create(
            user=self.user,
            title="Test Message 1",
            content="Test content 1",
            send_in_app=True,
            is_seen=False,
        )
        self.message2 = UserMessage.objects.create(
            user=self.user,
            title="Test Message 2",
            content="Test content 2",
            send_in_app=True,
            is_seen=True,
        )

    def test_list_messages(self):
        """Test getting list of user messages."""
        url = "/api/v1/messaging/is-app-messages/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("results", response.data)
        self.assertIn("unseen_count", response.data)
        self.assertEqual(response.data["unseen_count"], 1)
        self.assertEqual(len(response.data["results"]), 2)

    def test_retrieve_message(self):
        """Test getting a single message."""
        url = f"/api/v1/messaging/is-app-messages/{self.message1.id}/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Test Message 1")
        self.assertEqual(response.data["content"], "Test content 1")

    def test_mark_message_as_seen(self):
        """Test marking a message as seen."""
        url = f"/api/v1/messaging/is-app-messages/{self.message1.id}/seen/"
        response = self.client.post(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["is_seen"], True)

        # Check that the message is now marked as seen
        self.message1.refresh_from_db()
        self.assertTrue(self.message1.is_seen)

    def test_get_unseen_count(self):
        """Test getting unseen message count."""
        url = "/api/v1/messaging/is-app-messages/unseen-count/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["unseen_count"], 1)

    def test_get_unseen_messages(self):
        """Test getting only unseen messages."""
        url = "/api/v1/messaging/is-app-messages/unseen/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Test Message 1")

    def test_unauthorized_access(self):
        """Test that unauthenticated users cannot access messages."""
        self.client.force_authenticate(user=None)
        url = "/api/v1/messaging/is-app-messages/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class UserDeviceViewTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.client.force_authenticate(user=self.user)
        import uuid

        self.token = str(uuid.uuid4())

    def test_create_user_device(self):
        """Test creating a user device."""
        url = "/api/v1/messaging/is-app-messages/devices/sync/"
        data = {"token": self.token}
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        self.assertEqual(response.data["token"], self.token)

        # Check that the device was created
        device = UserDevice.objects.get(user=self.user, token=self.token)
        self.assertIsNotNone(device)

    def test_create_duplicate_device(self):
        """Test creating a device with the same token."""
        # Create first device
        UserDevice.objects.create(user=self.user, token=self.token)

        # Try to create another with same token
        url = "/api/v1/messaging/is-app-messages/devices/sync/"
        data = {"token": self.token}
        response = self.client.post(url, data)

        # Should still succeed (get_or_create behavior)
        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)

        # Should only have one device
        device_count = UserDevice.objects.filter(user=self.user, token=self.token).count()
        self.assertEqual(device_count, 1)

    def test_unauthorized_device_creation(self):
        """Test that unauthenticated users cannot create devices."""
        self.client.force_authenticate(user=None)
        url = "/api/v1/messaging/is-app-messages/devices/sync/"
        data = {"token": self.token}
        response = self.client.post(url, data)

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
