from django.conf import settings
from django.db import models
from django.utils import timezone

from accounts.validators import validate_document_file


class Conversation(models.Model):
    """Fil de discussion privé entre candidats, recruteurs et prestataires.

    Un seul fil est créé par paire d'utilisateurs (``pair_key``), ce qui évite
    les doublons quand deux personnes se contactent depuis plusieurs offres.
    """

    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL, related_name="conversations"
    )
    opportunity = models.ForeignKey(
        "opportunities.Opportunity",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="conversations",
        help_text="Offre à l'origine de la prise de contact (contexte).",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL,
        related_name="created_conversations",
    )
    pair_key = models.CharField(max_length=40, unique=True, db_index=True)
    last_message_at = models.DateTimeField(default=timezone.now, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_message_at"]
        verbose_name = "Conversation"
        verbose_name_plural = "Conversations"

    def __str__(self):
        names = ", ".join(str(user) for user in self.participants.all())
        return f"Conversation {self.pk} — {names}"

    def other_participant(self, user):
        return self.participants.exclude(pk=user.pk).first()

    def unread_count_for(self, user):
        return self.messages.filter(read_at__isnull=True).exclude(sender=user).count()

    def touch(self):
        self.last_message_at = timezone.now()
        self.save(update_fields=["last_message_at"])


class Message(models.Model):
    """Message texte ou pièce jointe échangé dans une conversation."""

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_messages"
    )
    body = models.TextField(blank=True)
    attachment = models.FileField(
        upload_to="messages/",
        null=True,
        blank=True,
        validators=[validate_document_file],
    )
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Message"
        verbose_name_plural = "Messages"

    def __str__(self):
        preview = self.body[:40] if self.body else "[pièce jointe]"
        return f"{self.sender} : {preview}"
