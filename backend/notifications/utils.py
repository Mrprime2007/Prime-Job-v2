from .models import Notification
from .tasks import send_email_notification_task


def dispatch_notification(
    recipient,
    notification_type: str,
    title: str,
    message: str,
    link: str = "",
    metadata: dict | None = None,
    send_email: bool = False,
):
    """Crée une notification en base et déclenche optionnellement un email asynchrone."""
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
            send_email_notification_task.delay(recipient.email, title, message)
        except Exception:
            # Fallback silencieux si Redis/Celery n'est pas démarré en développement local
            pass
    return notif
