from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    AdminDashboardStatsView,
    AdminToggleUserActiveView,
    AdminUserListView,
    AdminVerifyCompanyView,
    AdminVerifyProviderView,
    PlatformSettingViewSet,
    ReportViewSet,
)

router = DefaultRouter()
router.register("reports", ReportViewSet, basename="report")
router.register("settings", PlatformSettingViewSet, basename="platform-setting")

urlpatterns = [
    path("stats/", AdminDashboardStatsView.as_view(), name="admin-stats"),
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("users/<int:user_id>/toggle-active/", AdminToggleUserActiveView.as_view(), name="admin-toggle-user"),
    path("companies/<int:company_id>/verify/", AdminVerifyCompanyView.as_view(), name="admin-verify-company"),
    path("providers/<int:provider_id>/verify/", AdminVerifyProviderView.as_view(), name="admin-verify-provider"),
    path("", include(router.urls)),
]
