from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import AppRelease, AppReleaseSettings


class AppReleaseManifestView(APIView):
    """Read-only release manifest; drafts and unverified links never leave admin."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, *args, **kwargs):
        settings = AppReleaseSettings.objects.filter(pk=1).only("landing_enabled").first()
        releases = []
        queryset = AppRelease.objects.filter(published=True).order_by("-version_code")
        for release in queryset:
            releases.append(
                {
                    "version_code": release.version_code,
                    "version_name": release.version_name,
                    "released_at": release.released_at.isoformat() if release.released_at else None,
                    "changelog": release.changelog,
                    "mandatory": release.mandatory,
                    "downloads": {
                        "bazaar": release.bazaar_url or None,
                        "myket": release.myket_url or None,
                        "direct": release.direct_url or None,
                    },
                }
            )
        response = Response({"landing_enabled": bool(settings and settings.landing_enabled), "releases": releases})
        response["Cache-Control"] = "no-store, no-cache, max-age=0, must-revalidate"
        response["Pragma"] = "no-cache"
        response["Expires"] = "0"
        return response
