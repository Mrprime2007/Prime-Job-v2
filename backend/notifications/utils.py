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
):
    """Crée une notification en base et déclenche optionnellement un email.

    En développement (``EMAIL_ASYNC=False``), l'email est envoyé de façon
    synchrone : le backend console affiche immédiatement le message et aucun
    worker Celery/Redis n'est nécessaire. En production, mettre
    ``EMAIL_ASYNC=True`` pour déléguer l'envoi au worker Celery.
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
