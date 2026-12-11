from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from .models import Event, EventTicket, EventTicketPaymentRequest
from .views import EventRegisterView


class GroupTicketTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create(username="group-test")
        self.other = get_user_model().objects.create(username="other-test")
        self.event = Event.objects.create(title="Test", event_date=timezone.now(), seats_enabled=True, total_seats=10, price=0)
        self.factory = APIRequestFactory()

    def register(self, user, seats):
        request = self.factory.post("/", {"seat_numbers": seats}, format="json")
        force_authenticate(request, user=user)
        with patch.object(EventTicket, "ensure_ticket_identity"):
            return EventRegisterView.as_view()(request, pk=self.event.pk)

    def test_free_group_and_conflicting_seat(self):
        response = self.register(self.user, [1, 2, 3])
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data["tickets"]), 3)
        self.assertEqual(self.event.tickets.filter(status="active").count(), 3)
        self.assertEqual(self.register(self.other, [3, 4]).status_code, 400)
        self.assertEqual(self.event.tickets.count(), 3)

    def test_group_payment_updates_all_and_keeps_price(self):
        leader = EventTicket.objects.create(event=self.event, user=self.user, seat_number="1")
        member = EventTicket.objects.create(event=self.event, user=self.user, seat_number="2", group_leader=leader)
        payment = EventTicketPaymentRequest.objects.create(ticket=leader, user=self.user, group_amount=Decimal("25000"))
        self.assertEqual(payment.get_amount(), Decimal("25000"))
        payment.successful_request()
        leader.refresh_from_db()
        member.refresh_from_db()
        self.assertEqual((leader.status, member.status), ("active", "active"))
        payment.unsuccessful_request()
        member.refresh_from_db()
        self.assertEqual(member.status, "active")

    def test_invalid_duplicate_seats(self):
        self.assertEqual(self.register(self.user, [2, 2]).status_code, 400)
        self.assertFalse(self.event.tickets.exists())
