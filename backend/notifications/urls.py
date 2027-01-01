from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    DeviceTokenListView,
    DeviceTokenRegisterView,
    DeviceTokenUnregisterView,
    NotificationViewSet,
)

router = DefaultRouter()
router.register("", NotificationViewSet, basename="notification")

urlpatterns = [
    path("devices/register/", DeviceTokenRegisterView.as_view(), name="notification-device-register"),
    path("devices/unregister/", DeviceTokenUnregisterView.as_view(), name="notification-device-unregister"),
    path("devices/", DeviceTokenListView.as_view(), name="notification-device-list"),
    path("", include(router.urls)),
]
