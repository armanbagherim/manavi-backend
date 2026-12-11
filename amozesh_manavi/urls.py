from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.utils.translation import gettext_lazy as _
from filebrowser.sites import site
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

from .swagger import schema_view

admin.site.site_title = _("Amozesh-manavi Adminstoration")
admin.site.site_header = _("Amozesh-manavi Adminstoration")
admin.site.index_title = _("Amozesh-manavi Adminstoration")
admin.site.site_url = settings.SITE_URL

admin.site.index_template = "admin/dashboard.html"
admin.autodiscover()


urlpatterns = [
    path("admin/filebrowser/", site.urls),
    path("admin/", admin.site.urls),
    path("_nested_admin/", include("nested_admin.urls")),
    path("ckeditor/", include("ckeditor_uploader.urls")),
    path("tinymce/", include("tinymce.urls")),
    path(
        "swagger/",
        schema_view.with_ui("swagger", cache_timeout=0),
        name="schema-swagger-ui",
    ),
    path("v1/", include("apps.urls")),
    path("v1/token/", TokenObtainPairView.as_view(), name="v1_token_obtain_pair"),
    path("v1/token/refresh/", TokenRefreshView.as_view(), name="v1_token_refresh"),
    path("api/v1/", include("apps.urls")),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
