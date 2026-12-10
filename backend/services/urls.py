from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ServiceOfferingViewSet, ServiceRequestViewSet

router = DefaultRouter()
router.register("requests", ServiceRequestViewSet, basename="service-request")
router.register("", ServiceOfferingViewSet, basename="service-offering")

urlpatterns = [
    path("", include(router.urls)),
]
