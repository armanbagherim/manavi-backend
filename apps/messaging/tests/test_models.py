from django.contrib.auth import get_user_model
from django.test import TestCase

from apps.messaging.models import Group, GroupMessage, GroupUser, UserDevice, UserMessage

User = get_user_model()


class GroupModelTest(TestCase):
    def setUp(self):
        self.group = Group.objects.create(title="Test Group")

    def test_group_creation(self):
        """Test group creation."""
        self.assertEqual(self.group.title, "Test Group")
        self.assertIsNotNone(self.group.created_at)

    def test_group_str_representation(self):
        """Test group string representation."""
        self.assertEqual(str(self.group), "Test Group")


class GroupUserModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.group = Group.objects.create(title="Test Group")
        self.group_user = GroupUser.objects.create(group=self.group, user=self.user)

    def test_group_user_creation(self):
        """Test group user creation."""
        self.assertEqual(self.group_user.group, self.group)
        self.assertEqual(self.group_user.user, self.user)
        self.assertIsNotNone(self.group_user.created_at)

    def test_group_user_str_representation(self):
        """Test group user string representation."""
        expected_str = f"Test Group( {self.user} )"
        self.assertEqual(str(self.group_user), expected_str)

    def test_group_user_unique_constraint(self):
        """Test that group user has unique constraint."""
        # Try to create another group user with same group and user
        with self.assertRaises(Exception):
            GroupUser.objects.create(group=self.group, user=self.user)


class GroupMessageModelTest(TestCase):
    def setUp(self):
        self.group = Group.objects.create(title="Test Group")
        self.group_message = GroupMessage.objects.create(
            group=self.group,
            title="Test Message",
            content="Test content",
            send_in_app=True,
            send_notification=False,
            send_email=False,
            send_sms=False,
        )

    def test_group_message_creation(self):
        """Test group message creation."""
        self.assertEqual(self.group_message.group, self.group)
        self.assertEqual(self.group_message.title, "Test Message")
        self.assertEqual(self.group_message.content, "Test content")
        self.assertTrue(self.group_message.send_in_app)
        self.assertFalse(self.group_message.send_notification)
        self.assertIsNotNone(self.group_message.created_at)

    def test_group_message_str_representation(self):
        """Test group message string representation."""
        # The actual string is in Persian, so we just check it contains the ID
        str_repr = str(self.group_message)
        self.assertIn(str(self.group_message.id), str_repr)


class UserMessageModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        self.user_message = UserMessage.objects.create(
            user=self.user,
            title="Test Message",
            content="Test content",
            send_in_app=True,
            send_notification=False,
            send_email=False,
            send_sms=False,
            is_seen=False,
        )

    def test_user_message_creation(self):
        """Test user message creation."""
        self.assertEqual(self.user_message.user, self.user)
        self.assertEqual(self.user_message.title, "Test Message")
        self.assertEqual(self.user_message.content, "Test content")
        self.assertTrue(self.user_message.send_in_app)
        self.assertFalse(self.user_message.is_seen)
        self.assertIsNotNone(self.user_message.created_at)

    def test_user_message_str_representation(self):
        """Test user message string representation."""
        # The actual string is in Persian, so we just check it contains the ID
        str_repr = str(self.user_message)
        self.assertIn(str(self.user_message.id), str_repr)

    def test_user_message_send_types(self):
        """Test user message send type choices."""
        self.assertEqual(UserMessage.SendType.SMS, 1)
        self.assertEqual(UserMessage.SendType.EMAIL, 2)
        self.assertEqual(UserMessage.SendType.IN_APP, 3)
        self.assertEqual(UserMessage.SendType.NOTIFICATION, 4)

    def test_user_message_send_message_classmethod(self):
        """Test user message send_message class method."""
        send_types = [UserMessage.SendType.IN_APP, UserMessage.SendType.EMAIL]
        message = UserMessage.send_message(
            user=self.user,
            send_types=send_types,
            subject="Test Subject",
            message="Test Message",
            event_type=1,
            event_data="{}",
        )

        self.assertEqual(message.user, self.user)
        self.assertEqual(message.title, "Test Subject")
        self.assertEqual(message.content, "Test Message")
        self.assertTrue(message.send_in_app)
        self.assertTrue(message.send_email)
        self.assertFalse(message.send_notification)
        self.assertFalse(message.send_sms)


class UserDeviceModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="testuser", email="test@example.com", password="testpass123")
        import uuid

        self.token = uuid.uuid4()
        self.user_device = UserDevice.objects.create(user=self.user, token=self.token)

    def test_user_device_creation(self):
        """Test user device creation."""
        self.assertEqual(self.user_device.user, self.user)
        self.assertEqual(self.user_device.token, self.token)
        self.assertIsNotNone(self.user_device.created_at)

    def test_user_device_token_uniqueness(self):
        """Test that user device token is unique."""
        import uuid

        new_token = uuid.uuid4()
        # This should work
        UserDevice.objects.create(user=self.user, token=new_token)

        # This should fail due to unique constraint
        with self.assertRaises(Exception):
            UserDevice.objects.create(user=self.user, token=self.token)
