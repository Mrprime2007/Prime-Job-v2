from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import permissions, status, viewsets
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.decorators import action
from rest_framework.response import Response

from accounts.models import UserRole
from notifications.utils import dispatch_notification
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer

User = get_user_model()


def _can_chat(first, second) -> bool:
    """La messagerie relie les candidats, recruteurs/entreprises et prestataires."""
    if first.pk == second.pk:
        return False
    allowed = {UserRole.CANDIDAT, UserRole.RECRUTEUR, UserRole.PRESTATAIRE}
    return first.role in allowed and second.role in allowed


class ConversationViewSet(viewsets.ModelViewSet):
    """Conversations privées et messages entre candidats, recruteurs et prestataires."""

    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "head", "options"]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "user"

    def get_queryset(self):
        return (
            Conversation.objects.filter(participants=self.request.user)
            .select_related("opportunity")
            .prefetch_related("participants", "messages")
        )

    def _notify_recipient(self, conversation, recipient, message):
        preview = message.body.strip()[:140] or "Pièce jointe"
        dispatch_notification(
            recipient=recipient,
            notification_type="MESSAGE",
            title=f"Nouveau message de {message.sender}",
            message=preview,
            link=f"/messages?participant={message.sender_id}",
            metadata={"conversation_id": conversation.pk},
            send_email=True,
        )

    def _create_message(self, conversation, sender, body, attachment=None):
        message = Message.objects.create(
            conversation=conversation,
            sender=sender,
            body=body,
            attachment=attachment,
        )
        conversation.touch()
        recipient = conversation.other_participant(sender)
        if recipient is not None:
            self._notify_recipient(conversation, recipient, message)
        return message

    def create(self, request, *args, **kwargs):
        participant_id = request.data.get("participant_id")
        if participant_id in (None, ""):
            return Response(
                {"detail": "Le destinataire (participant_id) est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        other = User.objects.filter(pk=participant_id).first()
        if other is None:
            return Response(
                {"detail": "Destinataire introuvable."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not _can_chat(request.user, other):
            return Response(
                {"detail": "La messagerie relie candidats, recruteurs/entreprises et prestataires."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        first_id, second_id = sorted([request.user.pk, other.pk])
        pair_key = f"{first_id}-{second_id}"

        opportunity = None
        opportunity_id = request.data.get("opportunity_id")
        if opportunity_id:
            from opportunities.models import Opportunity

            opportunity = Opportunity.objects.filter(pk=opportunity_id).first()

        conversation, created = Conversation.objects.get_or_create(
            pair_key=pair_key,
            defaults={"created_by": request.user, "opportunity": opportunity},
        )
        if created:
            conversation.participants.set([request.user, other])

        body = (request.data.get("message") or "").strip()
        attachment = request.FILES.get("attachment")
        if body or attachment:
            self._create_message(conversation, request.user, body, attachment)

        conversation = self.get_queryset().get(pk=conversation.pk)
        serializer = self.get_serializer(conversation)
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(serializer.data, status=response_status)

    @action(detail=True, methods=["get", "post"], url_path="messages")
    def messages(self, request, pk=None):
        conversation = self.get_object()

        if request.method == "GET":
            queryset = conversation.messages.select_related("sender")
            serializer = MessageSerializer(queryset, many=True, context={"request": request})
            return Response(serializer.data)

        body = (request.data.get("body") or "").strip()
        attachment = request.FILES.get("attachment")
        if len(body) > 4000:
            return Response(
                {"detail": "Le message ne doit pas d?passer 4000 caract?res."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not body and not attachment:
            return Response(
                {"detail": "Le message est vide."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        message = self._create_message(conversation, request.user, body, attachment)
        serializer = MessageSerializer(message, context={"request": request})
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="read")
    def mark_read(self, request, pk=None):
        conversation = self.get_object()
        updated = (
            conversation.messages.filter(read_at__isnull=True)
            .exclude(sender=request.user)
            .update(read_at=timezone.now())
        )
        return Response({"marked_read": updated})

    @action(detail=False, methods=["get"], url_path="unread_count")
    def unread_count(self, request):
        count = (
            Message.objects.filter(
                conversation__participants=request.user,
                read_at__isnull=True,
            )
            .exclude(sender=request.user)
            .count()
        )
        return Response({"unread_count": count})
