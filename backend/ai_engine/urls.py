from django.urls import path

from .views import (
    GeocodeView,
    PrimeAssistantView,
    PrimeCVView,
    PrimeCareerView,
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
    path("primecv/", PrimeCVView.as_view(), name="ai-primecv"),
    path("primecareer/", PrimeCareerView.as_view(), name="ai-primecareer"),
    path("primeinterview/questions/", PrimeInterviewQuestionsView.as_view(), name="ai-primeinterview-questions"),
    path("primeinterview/evaluate/", PrimeInterviewEvaluateView.as_view(), name="ai-primeinterview-evaluate"),
    path("primesearch/", PrimeSearchView.as_view(), name="ai-primesearch"),
    path("assistant/", PrimeAssistantView.as_view(), name="ai-assistant"),
    path("geocode/", GeocodeView.as_view(), name="ai-geocode"),
    path("reverse-geocode/", ReverseGeocodeView.as_view(), name="ai-reverse-geocode"),
]
