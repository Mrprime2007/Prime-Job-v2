from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import UserRole


class IsCandidate(BasePermission):
    message = "Accès réservé aux candidats."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.CANDIDAT
        )


class IsRecruiter(BasePermission):
    message = "Accès réservé aux entreprises et recruteurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.RECRUTEUR
        )


class IsProvider(BasePermission):
    message = "Accès réservé aux prestataires de services."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == UserRole.PRESTATAIRE
        )


class IsAdminRole(BasePermission):
    message = "Accès réservé aux administrateurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == UserRole.ADMIN or request.user.is_superuser)
        )


class IsRecruiterOrAdmin(BasePermission):
    """Autorise les recruteurs et les administrateurs (modération incluse)."""

    message = "Accès réservé aux recruteurs et aux administrateurs."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (
                request.user.role in (UserRole.RECRUTEUR, UserRole.ADMIN)
                or request.user.is_superuser
            )
        )


class IsRecruiterOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (UserRole.RECRUTEUR, UserRole.ADMIN)
        )


class IsProviderOrReadOnly(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role in (UserRole.PRESTATAIRE, UserRole.ADMIN)
        )
