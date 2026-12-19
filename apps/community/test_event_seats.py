from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from .models import Event, EventTicket, EventTicketPaymentRequest
from .serializers import EventSerializer
from .views import EventRegisterView


class PaidEventSeatsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create(username="seat-test")
        # Paid event with capacity only: admin never flipped the seats flag.
        self.event = Event.objects.create(
            title="Paid",
            event_date=timezone.now(),
            capacity=10,
            price=Decimal("100000"),
        )
        self.free_event = Event.objects.create(
            title="Free",
            event_date=timezone.now(),
            capacity=10,
            price=Decimal("0"),
        )
        self.factory = APIRequestFactory()

    def test_paid_event_exposes_seats_from_capacity(self):
        data = EventSerializer(self.event).data
        self.assertTrue(data["seats_enabled"])
        self.assertEqual(data["total_seats"], 10)
        self.assertEqual(data["available_seats"], 10)

    def test_free_event_without_flag_has_no_seats(self):
        data = EventSerializer(self.free_event).data
        self.assertFalse(data["seats_enabled"])
        self.assertIsNone(data["total_seats"])

    def register(self, event, payload):
        request = self.factory.post("/", payload, format="json")
        force_authenticate(request, user=self.user)
        with patch.object(EventTicket, "ensure_ticket_identity"):
            return EventRegisterView.as_view()(request, pk=event.pk)

    def test_paid_event_requires_seat_selection(self):
        response = self.register(self.event, {})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(self.event.tickets.exists())

    def test_paid_event_accepts_valid_seat(self):
        from types import SimpleNamespace

        fake = SimpleNamespace(
            terminal_url="https://example.com/pay",
            msg="",
            to_dict=lambda: {"terminal_url": "https://example.com/pay"},
        )
        with patch.object(EventTicketPaymentRequest, "pay_request", return_value=fake):
            response = self.register(self.event, {"seat_numbers": [3]})
        self.assertEqual(response.status_code, 200)
        ticket = self.event.tickets.get(user=self.user)
        self.assertEqual(ticket.seat_number, "3")
