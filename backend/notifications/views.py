from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import DeviceToken, Notification
from .serializers import DeviceTokenRegisterSerializer, DeviceTokenSerializer, NotificationSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """Consultation et marquage des notifications utilisateur."""

    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        unread_only = self.request.query_params.get("unread")
        if unread_only == "true":
            qs = qs.filter(is_read=False)
        return qs

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({"unread_count": count})

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save(update_fields=["is_read"])
        return Response(NotificationSerializer(notif).data)

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        updated = Notification.objects.filter(recipient=request.user, is_read=False).update(
            is_read=True
        )
        return Response({"marked_read": updated})


class DeviceTokenRegisterView(APIView):
    """Enregistre/active un token FCM pour l'utilisateur connecté."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "user"

    def post(self, request):
        serializer = DeviceTokenRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token = serializer.validated_data["token"]
        platform = serializer.validated_data.get("platform") or DeviceToken.Platform.WEB
        device_info = serializer.validated_data.get("device_info") or {}

        obj, _created = DeviceToken.objects.update_or_create(
            token=token,
            defaults={
                "user": request.user,
                "platform": platform,
                "provider": "fcm",
                "is_active": True,
                "device_info": device_info,
            },
        )
        # Le token est unique: update_or_create le ré-associe à l'utilisateur courant.
        return Response(DeviceTokenSerializer(obj).data, status=status.HTTP_201_CREATED)


class DeviceTokenUnregisterView(APIView):
    """Désactive un token FCM (logout appareil / refus notifications)."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "user"

    def post(self, request):
        token = (request.data.get("token") or "").strip()
        if not token:
            return Response({"detail": "token requis."}, status=status.HTTP_400_BAD_REQUEST)
        updated = DeviceToken.objects.filter(user=request.user, token=token).update(is_active=False)
        return Response({"deactivated": updated})


class DeviceTokenListView(APIView):
    """Liste les tokens appareil actifs de l'utilisateur connecté."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "user"

    def get(self, request):
        qs = DeviceToken.objects.filter(user=request.user, is_active=True).order_by("-last_seen_at")
        return Response(DeviceTokenSerializer(qs, many=True).data)
