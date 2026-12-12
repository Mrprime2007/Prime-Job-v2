from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.models import ProviderProfile, UserRole
from accounts.permissions import IsProvider, IsProviderOrReadOnly
from notifications.utils import dispatch_notification
from .filters import ServiceOfferingFilter
from .models import ServiceOffering, ServiceRequest
from .serializers import (
    ServiceOfferingSerializer,
    ServiceRequestSerializer,
    ServiceRequestStatusUpdateSerializer,
)


class ServiceOfferingViewSet(viewsets.ModelViewSet):
    """Catalogue et gestion des services professionnels."""

    serializer_class = ServiceOfferingSerializer
    permission_classes = [IsProviderOrReadOnly]
    filterset_class = ServiceOfferingFilter
    search_fields = ["title", "description", "domain", "city"]
    lookup_field = "slug"

    def get_queryset(self):
        qs = ServiceOffering.objects.select_related(
            "provider", "provider__user"
        ).prefetch_related("skills")
        user = self.request.user
        if self.action in ("list", "retrieve"):
            if user.is_authenticated and user.role == UserRole.ADMIN:
                return qs
            if user.is_authenticated and user.role == UserRole.PRESTATAIRE:
                if self.request.query_params.get("mine") == "true":
                    return qs.filter(provider__user=user)
            return qs.filter(is_active=True)
        if user.is_authenticated and user.role == UserRole.ADMIN:
            return qs
        if user.is_authenticated:
            return qs.filter(provider__user=user)
        return qs.none()

    def perform_create(self, serializer):
        provider, _ = ProviderProfile.objects.get_or_create(
            user=self.request.user,
            defaults={"business_name": str(self.request.user)},
        )
        serializer.save(provider=provider)

    def perform_update(self, serializer):
        obj = self.get_object()
        if obj.provider.user != self.request.user and self.request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Vous ne pouvez modifier que vos propres prestations.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.provider.user != self.request.user and self.request.user.role != UserRole.ADMIN:
            raise PermissionDenied("Vous ne pouvez supprimer que vos propres prestations.")
        instance.delete()


class ServiceRequestViewSet(viewsets.ModelViewSet):
    """Soumission et suivi des demandes de prestations."""

    serializer_class = ServiceRequestSerializer

    def get_permissions(self):
        if self.action == "create":
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = ServiceRequest.objects.select_related("service", "service__provider", "service__provider__user")
        if user.role == UserRole.ADMIN:
            return qs
        if user.role == UserRole.PRESTATAIRE:
            return qs.filter(service__provider__user=user)
        return qs.filter(requester=user)

    def perform_create(self, serializer):
        requester = self.request.user if self.request.user.is_authenticated else None
        req_obj = serializer.save(requester=requester)
        dispatch_notification(
            recipient=req_obj.service.provider.user,
            notification_type="DEMANDE_SERVICE",
            title=f"Nouvelle demande : {req_obj.service.title}",
            message=f"{req_obj.requester_name} vous a envoyé une demande pour « {req_obj.service.title} ».",
            link="/espace/prestataire",
            metadata={"service_request_id": req_obj.id},
            send_email=True,
        )

    @action(detail=True, methods=["patch", "post"], permission_classes=[IsProvider])
    def update_status(self, request, pk=None):
        service_request = self.get_object()
        if (
            service_request.service.provider.user != request.user
            and request.user.role != UserRole.ADMIN
        ):
            raise PermissionDenied("Action réservée au prestataire concerné.")

        serializer = ServiceRequestStatusUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        service_request.status = serializer.validated_data["status"]
        if "provider_reply" in serializer.validated_data:
            service_request.provider_reply = serializer.validated_data["provider_reply"]
        service_request.save()

        if service_request.requester:
            dispatch_notification(
                recipient=service_request.requester,
                notification_type="STATUT_SERVICE",
                title=f"Demande mise à jour : {service_request.service.title}",
                message=f"Votre demande est passée au statut « {service_request.get_status_display()} ».",
                link="/services",
                metadata={"service_request_id": service_request.id},
                send_email=True,
            )
        return Response(ServiceRequestSerializer(service_request).data)
