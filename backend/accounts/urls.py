from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CandidateProfileMeView,
    CompanyProfileMeView,
    EmailVerificationConfirmView,
    EmailVerificationRequestView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProviderProfileMeView,
    PublicCompanyDetailView,
    PublicCompanyListView,
    RegisterView,
    SkillListView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path(
        "email-verification/",
        EmailVerificationRequestView.as_view(),
        name="email-verification-request",
    ),
    path(
        "email-verification/confirm/",
        EmailVerificationConfirmView.as_view(),
        name="email-verification-confirm",
    ),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("profile/candidate/", CandidateProfileMeView.as_view(), name="profile-candidate"),
    path("profile/company/", CompanyProfileMeView.as_view(), name="profile-company"),
    path("profile/provider/", ProviderProfileMeView.as_view(), name="profile-provider"),
    path("companies/", PublicCompanyListView.as_view(), name="public-company-list"),
    path("companies/<slug:slug>/", PublicCompanyDetailView.as_view(), name="public-company-detail"),
    path("skills/", SkillListView.as_view(), name="skill-list"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="password-reset-confirm"),
]
