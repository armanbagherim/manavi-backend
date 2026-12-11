from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.http import FileResponse, Http404
import os
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import GenericViewSet, ModelViewSet, ReadOnlyModelViewSet

from apps.account.permissions import IsSuperUser
from apps.base.models import UserReview
from apps.blog.models import Post
from apps.blog.serializers import PostListSerializer

from .models import (
    AboutUs,
    Landing,
    RadioStation,
    RadioPost,
    Slider,
    SliderItem,
    UserReviewPage,
)
from .serializers import (
    AboutUsSerializer,
    LandingSerializer,
    RadioStationSerializer,
    RadioTrackSerializer,
    RadioPostSerializer,
    SliderItemSerializer,
    SliderSerializer,
    UserReviewPageSerializer,
    UserReviewPublicSerializer,
    UserReviewSubmitSerializer,
)


class LandingGenericViewSet(GenericViewSet):
    serializer_class = LandingSerializer

    def get_serializer_class(self):
        if self.action == "get_latest_posts":
            return PostListSerializer
        return self.serializer_class

    def get_queryset(self):

        if self.action == "get_latest_posts":
            return (
                Post.objects.filter(status=Post.PostStatus.PUBLISHED, is_active=True)
                .select_related("author")
                .order_by("-created_at")
                .all()
            )

        return Landing.objects.prefetch_related(
            "reviews",
            "faqs",
            "products",
            "discussions",
            "discussions__category",
            "discussions__author",
            "podcasts",
            "podcasts__category",
            "podcasts__author",
            "special_courses",
            "special_courses__category",
            "special_courses__author",
            "seminars",
            "seminar_banners",
        ).all()

    def list(self, request, *args, **kwargs):
        instance = self.get_queryset().first()

        # If no landing exists yet, return an empty serializer with default/null values
        if not instance:
            instance = Landing()

        serializer = self.get_serializer(instance, many=False)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"])
    def get_latest_posts(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class AboutUsGenericViewSet(GenericViewSet):
    serializer_class = AboutUsSerializer

    def get_queryset(self):
        return AboutUs.objects.prefetch_related("our_goals").all()

    def list(self, request, *args, **kwargs):
        instance = self.get_queryset().first()

        # If no about-us exists yet, return an empty serializer with default/null values
        if not instance:
            instance = AboutUs()

        serializer = self.get_serializer(instance, many=False)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserReviewsGenericViewSet(GenericViewSet):
    serializer_class = UserReviewPageSerializer
    permission_classes = [AllowAny]
    lookup_value_regex = r"\d+"

    def get_serializer_class(self):
        if self.action == "submit":
            return UserReviewSubmitSerializer
        return super().get_serializer_class()

    def get_queryset(self):
        return UserReviewPage.objects.all()

    def list(self, request, *args, **kwargs):
        instance = self.get_queryset().first()

        # If no page exists yet, return an empty serializer with default/null values
        if not instance:
            instance = UserReviewPage()

        serializer = self.get_serializer(instance, many=False)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def retrieve(self, request, *args, **kwargs):
        review = get_object_or_404(
            UserReview.objects.filter(status="approved"), pk=kwargs["pk"]
        )
        serializer = UserReviewPublicSerializer(
            review, context=self.get_serializer_context()
        )
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated])
    def submit(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = serializer.save()
        return Response(
            {
                "id": review.pk,
                "status": "pending",
                "message": _("نظر شما با موفقیت ارسال شد و در انتظار تأیید است."),
            },
            status=status.HTTP_201_CREATED,
        )


class HomeSliderViewSet(GenericViewSet):
    serializer_class = SliderSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Slider.objects.filter(is_active=True).prefetch_related(
            Prefetch(
                "items",
                queryset=SliderItem.objects.filter(is_active=True).order_by(
                    "sort_order", "id"
                ),
            )
        ).order_by("created_at", "id")

    def list(self, request, *args, **kwargs):
        slider = self.get_queryset().first()
        if not slider:
            return Response(None, status=status.HTTP_200_OK)

        serializer = self.get_serializer(slider)
        return Response(serializer.data, status=status.HTTP_200_OK)


class SliderViewSet(ModelViewSet):
    serializer_class = SliderSerializer
    permission_classes = [IsSuperUser]

    def get_queryset(self):
        return Slider.objects.prefetch_related(
            Prefetch(
                "items",
                queryset=SliderItem.objects.order_by("sort_order", "id"),
            )
        ).order_by("created_at", "id")


class SliderItemViewSet(ModelViewSet):
    serializer_class = SliderItemSerializer
    permission_classes = [IsSuperUser]

    def get_queryset(self):
        queryset = SliderItem.objects.select_related("slider").order_by(
            "sort_order", "id"
        )
        slider_id = self.request.query_params.get("slider")
        if slider_id:
            queryset = queryset.filter(slider_id=slider_id)
        return queryset

    @action(detail=False, methods=["post"])
    def reorder(self, request, *args, **kwargs):
        ordered_ids = request.data.get("ordered_ids") or request.data.get("ids") or []
        if not isinstance(ordered_ids, list) or not ordered_ids:
            return Response(
                {"detail": "ordered_ids is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        unique_ids = set(ordered_ids)
        if len(ordered_ids) != len(unique_ids):
            return Response(
                {"detail": "ordered_ids must not contain duplicates."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        items = {
            item.id: item
            for item in self.get_queryset().filter(id__in=unique_ids)
        }
        if len(items) != len(unique_ids):
            return Response(
                {"detail": "Invalid slider item ids."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        for index, item_id in enumerate(ordered_ids):
            item = items[item_id]
            item.sort_order = index
            item.save(update_fields=["sort_order", "updated_at"])

        return Response({"status": "ok"}, status=status.HTTP_200_OK)


class RadioPostViewSet(ReadOnlyModelViewSet):
    serializer_class = RadioPostSerializer
    permission_classes = [AllowAny]
    queryset = RadioPost.objects.filter(is_published=True).prefetch_related("audios")

    @action(detail=True, methods=["get"], url_path=r"audio/(?P<audio_id>\d+)/download")
    def download_audio(self, request, pk=None, audio_id=None):
        audio = get_object_or_404(self.get_object().audios, pk=audio_id)
        try:
            return FileResponse(audio.audio.open("rb"), as_attachment=True, filename=os.path.basename(audio.audio.name))
        except (FileNotFoundError, OSError):
            raise Http404("فایل صوتی در دسترس نیست")


class RadioViewSet(GenericViewSet):
    serializer_class = RadioStationSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return RadioStation.objects.filter(is_active=True).order_by("id")

    def list(self, request, *args, **kwargs):
        station = self.get_queryset().first()
        if not station:
            return Response(
                {"station": None, "tracks": []}, status=status.HTTP_200_OK
            )

        context = self.get_serializer_context()
        tracks = station.tracks.filter(is_active=True).order_by("ordering", "id")
        return Response(
            {
                "station": RadioStationSerializer(station, context=context).data,
                "tracks": RadioTrackSerializer(tracks, many=True, context=context).data,
            },
            status=status.HTTP_200_OK,
        )
