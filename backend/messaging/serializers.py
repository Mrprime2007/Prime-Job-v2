from rest_framework import serializers

from accounts.serializers import UserPublicSerializer
from .models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender_detail = UserPublicSerializer(source="sender", read_only=True)
    is_mine = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "sender",
            "sender_detail",
            "body",
            "attachment",
            "read_at",
            "is_mine",
            "created_at",
        ]
        read_only_fields = ["id", "conversation", "sender", "read_at", "created_at"]

    def get_is_mine(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.sender_id == request.user.id)

    def validate_body(self, value):
        text = (value or "").strip()
        if len(text) > 4000:
            raise serializers.ValidationError("Le message ne doit pas d?passer 4000 caract?res.")
        return text


class ConversationSerializer(serializers.ModelSerializer):
    participants = UserPublicSerializer(many=True, read_only=True)
    other_participant = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    opportunity_title = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            "id",
            "participants",
            "other_participant",
            "opportunity",
            "opportunity_title",
            "last_message",
            "unread_count",
            "last_message_at",
            "created_at",
        ]

    def get_other_participant(self, obj):
        request = self.context.get("request")
        if not request:
            return None
        other = obj.other_participant(request.user)
        return UserPublicSerializer(other).data if other else None

    def get_last_message(self, obj):
        message = obj.messages.order_by("-created_at").first()
        if not message:
            return None
        return MessageSerializer(message, context=self.context).data

    def get_unread_count(self, obj):
        request = self.context.get("request")
        if not request:
            return 0
        return obj.unread_count_for(request.user)

    def get_opportunity_title(self, obj):
        return obj.opportunity.title if obj.opportunity else ""
