from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """Point de contrôle santé de l'API."""
    return Response({"status": "ok", "service": "prime-job-v2", "version": "2.0.0"})


urlpatterns = [
    path("health/", health_check, name="root-health-check"),
    path("admin/", admin.site.urls),
    path("api/v1/health/", health_check, name="health-check"),
    # Documentation OpenAPI
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # API v1
    path("api/v1/auth/", include("accounts.urls")),
    path("api/v1/opportunities/", include("opportunities.urls")),
    path("api/v1/applications/", include("applications.urls")),
    path("api/v1/services/", include("services.urls")),
    path("api/v1/notifications/", include("notifications.urls")),
    path("api/v1/messaging/", include("messaging.urls")),
    path("api/v1/moderation/", include("moderation.urls")),
    path("api/v1/ai/", include("ai_engine.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
