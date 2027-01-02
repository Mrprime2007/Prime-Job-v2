from django.urls import path

from .views import (
    AIDiagnosticsView,
    GeolocateView,
    GeocodeView,
    JobFamilyListView,
    PrimeAssistantView,
    PrimeCVView,
    PrimeCareerView,
    PrimeCoverLetterView,
    PrimeInterviewEvaluateView,
    PrimeInterviewQuestionsView,
    PrimeMatchOpportunityView,
    PrimeMatchRecommendationsView,
    PrimeSearchView,
    ReverseGeocodeView,
)

urlpatterns = [
    path("primematch/recommendations/", PrimeMatchRecommendationsView.as_view(), name="ai-primematch-recommendations"),
    path("primematch/<slug:slug>/", PrimeMatchOpportunityView.as_view(), name="ai-primematch-detail"),
    path("job-families/", JobFamilyListView.as_view(), name="ai-job-families"),
    path("primecv/", PrimeCVView.as_view(), name="ai-primecv"),
    path("primecoverletter/", PrimeCoverLetterView.as_view(), name="ai-primecoverletter"),
    path("primecareer/", PrimeCareerView.as_view(), name="ai-primecareer"),
    path("primeinterview/questions/", PrimeInterviewQuestionsView.as_view(), name="ai-primeinterview-questions"),
    path("primeinterview/evaluate/", PrimeInterviewEvaluateView.as_view(), name="ai-primeinterview-evaluate"),
    path("primesearch/", PrimeSearchView.as_view(), name="ai-primesearch"),
    path("assistant/", PrimeAssistantView.as_view(), name="ai-assistant"),
    path("geocode/", GeocodeView.as_view(), name="ai-geocode"),
    path("geolocate/", GeolocateView.as_view(), name="ai-geolocate"),
    path("diagnostics/", AIDiagnosticsView.as_view(), name="ai-diagnostics"),
    path("reverse-geocode/", ReverseGeocodeView.as_view(), name="ai-reverse-geocode"),
]
