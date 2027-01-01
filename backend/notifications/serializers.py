from rest_framework import serializers

from .models import DeviceToken, Notification


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            "id",
            "notification_type",
            "title",
            "message",
            "link",
            "is_read",
            "metadata",
            "created_at",
        ]
        read_only_fields = ["id", "notification_type", "title", "message", "link", "metadata", "created_at"]


class DeviceTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model = DeviceToken
        fields = ["id", "token", "platform", "provider", "is_active", "device_info", "last_seen_at", "created_at"]
        read_only_fields = ["id", "provider", "is_active", "last_seen_at", "created_at"]


class DeviceTokenRegisterSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=512)
    platform = serializers.ChoiceField(choices=DeviceToken.Platform.choices, default=DeviceToken.Platform.WEB)
    device_info = serializers.DictField(required=False, default=dict)

    def validate_token(self, value):
        token = (value or "").strip()
        if len(token) < 20:
            raise serializers.ValidationError("Token FCM invalide.")
        return token
