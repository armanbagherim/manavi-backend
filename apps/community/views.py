from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import generics, permissions, status
from rest_framework.filters import OrderingFilter
from rest_framework.pagination import LimitOffsetPagination
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.payment.models import Gateway

from .models import (
    Donation,
    DonationCampaign,
    DonationPaymentRequest,
    Event,
    EventPageHero,
    EventTicket,
    EventTicketPaymentRequest,
    GratitudePost,
    GratitudeReaction,
    GratitudeReply,
    GratitudeRepost,
    OnlineSession,
    SessionRegistration,
)
from .serializers import (
    CheckInSerializer,
    DonationCampaignSerializer,
    DonationCreateSerializer,
    DonationSerializer,
    EventAttendeeSerializer,
    EventPageHeroSerializer,
    EventRegisterSerializer,
    EventSerializer,
    EventTicketSerializer,
    GratitudePostCreateSerializer,
    GratitudePostSerializer,
    GratitudeReactSerializer,
    GratitudeReplySerializer,
    OnlineSessionSerializer,
    SessionRegistrationSerializer,
)


class OnlineSessionListView(generics.ListAPIView):
    """لیست جلسات آنلاین (عمومی)"""

    serializer_class = OnlineSessionSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["session_type", "is_active"]
    ordering_fields = ["schedule_day", "schedule_time", "created_at"]
    ordering = ["schedule_day", "schedule_time"]

    def get_queryset(self):
        queryset = OnlineSession.objects.filter(is_active=True)
        # Only show sessions that have not ended yet (if end_date set)
        today = timezone.now().date()
        return queryset.filter(Q(end_date__isnull=True) | Q(end_date__gte=today))


class SessionRegisterView(APIView):
    """ثبتنام / لغو ثبتنام در جلسه"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        try:
            session = OnlineSession.objects.get(pk=pk, is_active=True)
        except OnlineSession.DoesNotExist:
            return Response({"error": _("Session not found")}, status=status.HTTP_404_NOT_FOUND)

        if session.is_full:
            return Response(
                {"error": _("This session is full")}, status=status.HTTP_400_BAD_REQUEST
            )

        registration, created = SessionRegistration.objects.get_or_create(
            session=session,
            user=request.user,
            defaults={"status": SessionRegistration.Status.ACTIVE},
        )
        if not created and registration.status == SessionRegistration.Status.CANCELLED:
            registration.status = SessionRegistration.Status.ACTIVE
            registration.save(update_fields=["status"])
        elif not created and registration.status == SessionRegistration.Status.ACTIVE:
            return Response(
                {"error": _("You are already registered for this session")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            SessionRegistrationSerializer(registration).data, status=status.HTTP_201_CREATED
        )

    def delete(self, request, pk):
        try:
            registration = SessionRegistration.objects.get(
                session_id=pk, user=request.user, status=SessionRegistration.Status.ACTIVE
            )
        except SessionRegistration.DoesNotExist:
            return Response(
                {"error": _("No active registration found")}, status=status.HTTP_404_NOT_FOUND
            )

        registration.status = SessionRegistration.Status.CANCELLED
        registration.save(update_fields=["status"])
        return Response({"message": _("Registration cancelled")}, status=status.HTTP_200_OK)


class MySessionsView(generics.ListAPIView):
    """جلسات ثبتنامشده کاربر"""

    serializer_class = SessionRegistrationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            SessionRegistration.objects.filter(
                user=self.request.user, status=SessionRegistration.Status.ACTIVE
            )
            .select_related("session")
            .order_by("session__schedule_day", "session__schedule_time")
        )


class GratitudePostListView(generics.ListAPIView):
    """دیوار شکرگزاری - لیست پستهای تاییدشده (عمومی)"""

    serializer_class = GratitudePostSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [OrderingFilter]
    pagination_class = LimitOffsetPagination
    ordering = ["-created_at", "-id"]

    def get_queryset(self):
        queryset = GratitudePost.objects.filter(is_approved=True, is_active=True).select_related("user")
        category = self.request.query_params.get("category")
        if category in GratitudePost.Category.values:
            queryset = queryset.filter(category=category)
        return queryset


class GratitudePostCreateView(generics.CreateAPIView):
    """ارسال پست جدید به دیوار شکرگزاری (متن و/یا صوت)"""

    serializer_class = GratitudePostCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, is_approved=False)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(
            {"message": _("Your post was submitted and will be published after review.")},
            status=status.HTTP_201_CREATED,
        )


class MyGratitudePostsView(generics.ListAPIView):
    """پستهای ارسالشده توسط کاربر"""

    serializer_class = GratitudePostSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GratitudePost.objects.filter(user=self.request.user).select_related("user")


class GratitudeReactionView(APIView):
    """لایک / دیسلایک یک پست شکرگزاری"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        serializer = GratitudeReactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reaction = serializer.validated_data["reaction"]
        post = get_object_or_404(GratitudePost, pk=pk, is_approved=True, is_active=True)

        with transaction.atomic():
            if reaction == "none":
                GratitudeReaction.objects.filter(post=post, user=request.user).delete()
            else:
                GratitudeReaction.objects.update_or_create(
                    post=post, user=request.user, defaults={"reaction": reaction}
                )

        return Response(
            {
                "likes_count": post.likes_count,
                "dislikes_count": post.dislikes_count,
                "reposts_count": post.reposts_count,
                "replies_count": post.replies_count,
                "my_reaction": None if reaction == "none" else reaction,
            }
        )


class GratitudeRepostView(APIView):
    """بازنشر / لغو بازنشر پست شکرگزاری"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        post = get_object_or_404(GratitudePost, pk=pk, is_approved=True, is_active=True)

        with transaction.atomic():
            repost = GratitudeRepost.objects.filter(post=post, user=request.user).first()
            if repost:
                repost.delete()
                reposted = False
            else:
                GratitudeRepost.objects.create(post=post, user=request.user)
                reposted = True

        return Response({"reposts_count": post.reposts_count, "reposted": reposted})


class GratitudeReplyListCreateView(generics.ListCreateAPIView):
    """پاسخهای تاییدشده یک پست و ارسال پاسخ جدید"""

    serializer_class = GratitudeReplySerializer
    pagination_class = None

    def get_permissions(self):
        if self.request.method == "POST":
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_post(self):
        if not hasattr(self, "_post"):
            self._post = get_object_or_404(
                GratitudePost, pk=self.kwargs["pk"], is_approved=True, is_active=True
            )
        return self._post

    def get_queryset(self):
        return (
            GratitudeReply.objects.filter(post=self.get_post(), is_approved=True)
            .select_related("user")
            .order_by("created_at")
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, post=self.get_post(), is_approved=True)


class DonationListView(generics.ListAPIView):
    """سوابق حمایتهای مالی کاربر"""

    serializer_class = DonationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Donation.objects.filter(user=self.request.user).select_related("transaction", "campaign")


class DonationCreateView(APIView):
    """ایجاد حمایت مالی و شروع پرداخت"""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = DonationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        gateway = Gateway.objects.filter(is_active=True).first()
        if gateway is None:
            return Response(
                {"error": _("No active payment gateway found")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            donation = Donation.objects.create(
                user=request.user,
                amount=serializer.validated_data["amount"],
                note=serializer.validated_data.get("note", ""),
                campaign=serializer.validated_data.get("campaign"),
            )
            payment_request = DonationPaymentRequest.objects.create(
                donation=donation,
                user=request.user,
                user_selected_gateway=gateway,
            )

        pay_request_response = payment_request.pay_request(request)
        return Response(pay_request_response.to_dict(), status=status.HTTP_200_OK)


class DonationCampaignListView(generics.ListAPIView):
    """کمپینهای فعال حمایت مالی (عمومی)"""

    serializer_class = DonationCampaignSerializer
    permission_classes = [permissions.AllowAny]
    pagination_class = None
    queryset = DonationCampaign.objects.filter(is_active=True)


class DonationCampaignDetailView(generics.RetrieveAPIView):
    """جزئیات کمپین حمایت مالی (عمومی)"""

    serializer_class = DonationCampaignSerializer
    permission_classes = [permissions.AllowAny]
    queryset = DonationCampaign.objects.filter(is_active=True)


class EventPageHeroView(APIView):
    """بنر بالای صفحهٔ همایش‌ها (عمومی؛ آخرین رکورد فعال)"""

    permission_classes = [permissions.AllowAny]

    def get(self, request):
        hero = EventPageHero.objects.filter(is_visible=True).first()
        if hero is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(EventPageHeroSerializer(hero, context={"request": request}).data)


class EventListView(generics.ListAPIView):
    """لیست همایشها و رویدادها (عمومی)"""

    serializer_class = EventSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ["event_type", "is_active"]
    ordering_fields = ["event_date", "created_at"]
    ordering = ["event_date"]

    def get_queryset(self):
        return Event.objects.filter(is_active=True)


class EventDetailView(generics.RetrieveAPIView):
    serializer_class = EventSerializer
    permission_classes = [permissions.AllowAny]
    queryset = Event.objects.filter(is_active=True)


class EventSeatsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        event = get_object_or_404(Event, pk=pk, is_active=True)
        taken = event.tickets.exclude(status=EventTicket.Status.CANCELLED).exclude(
            seat_number=""
        )
        return Response({
            "total_seats": event.effective_total_seats,
            "taken_seats": list(taken.values_list("seat_number", flat=True)),
        })


class EventRegisterView(APIView):
    """ثبتنام در رویداد - رایگان مستقیم، پولی با درگاه"""

    permission_classes = [permissions.IsAuthenticated]

    @transaction.atomic
    def post(self, request, pk):
        try:
            event = Event.objects.select_for_update().get(pk=pk, is_active=True)
        except Event.DoesNotExist:
            return Response({"error": _("Event not found")}, status=status.HTTP_404_NOT_FOUND)

        serializer = EventRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        existing = event.tickets.filter(user=request.user, status__in=[EventTicket.Status.ACTIVE, EventTicket.Status.PENDING])
        if existing.exists():
            pending = existing.filter(status=EventTicket.Status.PENDING, group_leader__isnull=True).first()
            if pending and hasattr(pending, "payment_request"):
                # Never reuse a stored gateway URL: ZarinPal authorities
                # expire, which strands the user on the gateway error page.
                fresh = pending.payment_request.pay_request(request)
                if fresh.terminal_url:
                    pending.payment_request.payment_url = fresh.terminal_url
                    pending.payment_request.save(update_fields=["payment_url"])
                    return Response(fresh.to_dict(), status=status.HTTP_200_OK)
                return Response({"error": fresh.msg or "خطا در شروع پرداخت"}, status=400)
            return Response({"error": "برای این رویداد بلیت فعال یا پرداخت در انتظار دارید؛ بلیت‌های خود را در پروفایل بررسی کنید."}, status=400)
        legacy_seat = data.get("seat_number", "").strip()
        seats = data.get("seat_numbers")
        if seats is None:
            if legacy_seat and (not legacy_seat.isascii() or not legacy_seat.isdigit()):
                return Response({"error": "شماره صندلی نامعتبر است."}, status=400)
            seats = [int(legacy_seat)] if legacy_seat else []
        if event.effective_seats_enabled:
            total_seats = event.effective_total_seats
            if not total_seats or not seats or len(seats) != len(set(seats)) or any(s < 1 or s > total_seats for s in seats):
                return Response({"error": "لطفاً صندلی‌های معتبر و متفاوت انتخاب کنید."}, status=400)
        elif seats:
            return Response({"error": "انتخاب صندلی برای این رویداد فعال نیست."}, status=400)

        quantity = len(seats) if seats else 1
        occupied = event.tickets.exclude(status=EventTicket.Status.CANCELLED)
        if event.seat_capacity and occupied.count() + quantity > event.seat_capacity:
            return Response({"error": "ظرفیت کافی برای صندلی‌های انتخاب‌شده وجود ندارد."}, status=400)
        if seats and occupied.filter(seat_number__in=[str(s) for s in seats]).exists():
            return Response({"error": "یک یا چند صندلی انتخاب‌شده رزرو شده‌اند؛ لطفاً دوباره انتخاب کنید."}, status=400)
        gateway = None if event.is_free else Gateway.objects.filter(is_active=True).first()
        if not event.is_free and gateway is None:
            return Response({"error": "درگاه پرداخت فعالی وجود ندارد."}, status=400)

        tickets = []
        for number in seats or [None]:
            ticket = EventTicket.objects.create(
                event=event, user=request.user, seat_number=str(number) if number else "",
                status=EventTicket.Status.ACTIVE if event.is_free else EventTicket.Status.PENDING,
                group_leader=tickets[0] if tickets else None,
            )
            ticket.ensure_ticket_identity()
            tickets.append(ticket)
        if event.is_free:
            serialized = EventTicketSerializer(tickets, many=True, context={"request": request}).data
            return Response({"tickets": serialized} if "seat_numbers" in data else serialized[0], status=status.HTTP_201_CREATED)

        payment_request = EventTicketPaymentRequest.objects.create(
            ticket=tickets[0], user=request.user, user_selected_gateway=gateway,
            group_amount=event.price * quantity,
        )
        pay_request_response = payment_request.pay_request(request)
        if not pay_request_response.terminal_url:
            payment_request.unsuccessful_request()
        else:
            payment_request.payment_url = pay_request_response.terminal_url
            payment_request.save(update_fields=["payment_url"])
        return Response(pay_request_response.to_dict(), status=status.HTTP_200_OK)


class MyTicketsView(generics.ListAPIView):
    """بلیتهای رویدادهای کاربر"""

    serializer_class = EventTicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return (
            EventTicket.objects.filter(user=self.request.user)
            .select_related("event", "transaction")
            .order_by("-created_at")
        )


class EventCheckInView(APIView):
    """چکاین بلیت رویداد (کارمندان)"""

    permission_classes = [permissions.IsAdminUser]

    def post(self, request):
        serializer = CheckInSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ticket_code = serializer.validated_data["ticket_code"].strip()

        ticket = EventTicket.objects.select_related("user", "event").filter(ticket_code=ticket_code).first()
        if ticket is None or ticket.status != EventTicket.Status.ACTIVE:
            return Response({"error": _("Invalid ticket code")}, status=status.HTTP_400_BAD_REQUEST)
        if ticket.checked_in_at:
            return Response(
                {"error": _("This ticket has already been checked in")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ticket.checked_in_at = timezone.now()
        ticket.save(update_fields=["checked_in_at"])
        return Response(
            {
                "ok": True,
                "ticket_code": ticket.ticket_code,
                "attendee_name": " ".join(
                    part for part in (ticket.user.first_name, ticket.user.last_name) if part
                ).strip()
                or ticket.user.username
                or "کاربر",
                "event_title": ticket.event.title,
                "checked_in_at": ticket.checked_in_at,
            }
        )


class EventAttendeesView(generics.ListAPIView):
    """گزارش شرکتکنندگان رویداد (کارمندان)"""

    serializer_class = EventAttendeeSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = None

    def get_queryset(self):
        return (
            EventTicket.objects.filter(
                event_id=self.kwargs["pk"],
                status__in=[EventTicket.Status.ACTIVE, EventTicket.Status.PENDING],
            )
            .select_related("user", "event")
            .order_by("-created_at")
        )
