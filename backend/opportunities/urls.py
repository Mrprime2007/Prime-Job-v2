from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import OpportunityViewSet, SavedOpportunityListView

router = DefaultRouter()
router.register("", OpportunityViewSet, basename="opportunity")

urlpatterns = [
    path("saved/", SavedOpportunityListView.as_view(), name="saved-opportunities"),
    path("", include(router.urls)),
]
