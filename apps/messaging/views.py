from collections import OrderedDict

from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.serializers import Serializer
from rest_framework.viewsets import ModelViewSet

from .models import UserDevice, UserMessage
from .serializers import UserDeviceSerializer, UserMessageSerializer


def get_list_inapp_message_queryset(request, swagger_fake_view=False):
    if swagger_fake_view:
        return UserMessage.objects.none()
    return UserMessage.objects.filter(user=request.user, send_in_app=True).order_by("-created_at")


class MessagetListPagination(PageNumberPagination):
    def get_unseen_count(self):
        qs = get_list_inapp_message_queryset(self.request)
        return qs.filter(is_seen=False).count()

    def get_paginated_response(self, data):
        return Response(
            OrderedDict(
                [
                    ("unseen_count", self.get_unseen_count()),
                    ("count", self.page.paginator.count),
                    ("next", self.get_next_link()),
                    ("previous", self.get_previous_link()),
                    ("results", data),
                ]
            )
        )


class UserMessageView(ModelViewSet):
    serializer_class = UserMessageSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "id"
    pagination_class = MessagetListPagination

    def get_queryset(self):
        # Check if this is a schema generation request
        swagger_fake_view = getattr(self, "swagger_fake_view", False)
        return get_list_inapp_message_queryset(self.request, swagger_fake_view)

    @swagger_auto_schema(tags=["Messaging"])
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Messaging"])
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(tags=["Messaging"])
    def seen(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.is_seen = True
        obj.save()

        return Response({"is_seen": True})

    @swagger_auto_schema(tags=["Messaging"])
    def unseen_count(self, request, *args, **kwargs):
        """Get only the count of unseen messages."""
        qs = get_list_inapp_message_queryset(request)
        unseen_count = qs.filter(is_seen=False).count()
        return Response({"unseen_count": unseen_count})

    @swagger_auto_schema(tags=["Messaging"])
    def unseen_messages(self, request, *args, **kwargs):
        """Get only unseen messages (no pagination)."""
        qs = get_list_inapp_message_queryset(request)
        unseen_messages = qs.filter(is_seen=False)
        serializer = self.get_serializer(unseen_messages, many=True)
        return Response(serializer.data)


class UserDeviceView(ModelViewSet):
    serializer_class = UserDeviceSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "token"

    @swagger_auto_schema(tags=["Messaging"])
    def create(self, request, *args, **kwargs):
        serializer: UserDeviceSerializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        device_token = serializer.validated_data.get("token")
        user = self.request.user
        t, _ = UserDevice.objects.get_or_create(user=user, token=device_token)

        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_202_ACCEPTED, headers=headers)
