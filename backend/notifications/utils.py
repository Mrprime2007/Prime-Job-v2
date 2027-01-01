import logging

from django.conf import settings
from django.core.mail import send_mail

from .models import Notification
from .tasks import send_email_notification_task

logger = logging.getLogger(__name__)


def dispatch_notification(
    recipient,
    notification_type: str,
    title: str,
    message: str,
    link: str = "",
    metadata: dict | None = None,
    send_email: bool = False,
    send_push: bool = True,
):
    """Crée une notification en base, puis déclenche optionnellement email/push.

    - Email: synchrone en dev (EMAIL_ASYNC=False), Celery si EMAIL_ASYNC=True.
    - Push: Firebase/FCM si configuré (FIREBASE_ENABLED + service account). Best-effort.
    """
    notif = Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
        metadata=metadata or {},
    )

    if send_email and getattr(recipient, "email", None):
        try:
            if getattr(settings, "EMAIL_ASYNC", False):
                send_email_notification_task.delay(
                    recipient.email, title, message, link, notification_type
                )
            else:
                send_email_notification_task(
                    recipient.email, title, message, link, notification_type
                )
        except Exception:  # pragma: no cover - broker indisponible
            logger.exception("Impossible d'envoyer la notification email à %s", recipient.email)

    if send_push:
        try:
            from .push import send_push_to_user

            result = send_push_to_user(
                user=recipient,
                title=title,
                body=message,
                link=link,
                data={"notification_id": str(notif.id), **(metadata or {})},
                notification_type=notification_type,
            )
            # Ne loggue que les cas utiles pour éviter le bruit quand Firebase n'est pas configuré.
            if result.get("sent") or result.get("failed"):
                logger.info("Push notification %s: %s", notif.id, result)
        except Exception:
            logger.exception("Impossible d'envoyer la notification push à l'utilisateur %s", getattr(recipient, "id", None))

    return notif


def send_plain_email(recipient_email: str, subject: str, message: str):
    """Envoi simple conservé pour les scripts de maintenance."""
    return send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        fail_silently=True,
    )
