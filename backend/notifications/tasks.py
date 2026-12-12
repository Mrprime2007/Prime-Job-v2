from celery import shared_task

from notifications.emails import send_notification_email


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 3},
)
def send_email_notification_task(
    self,
    recipient_email: str,
    subject: str,
    message: str,
    link: str = "",
    notification_type: str = "INFO",
):
    """Envoie une notification par email en tâche de fond Celery.

    ``subject`` reste le premier argument pour compatibilité avec les appels
    historiques, mais le rendu HTML est centralisé dans ``notifications.emails``.
    """
    return send_notification_email(
        recipient_email,
        title=subject,
        message=message,
        link=link,
        notification_type=notification_type,
    )


@shared_task
def close_expired_opportunities_task():
    """Clôture automatiquement les offres dont la date limite est dépassée."""
    from opportunities.models import Opportunity
    from django.utils import timezone

    today = timezone.localdate()
    expired_count = Opportunity.objects.filter(
        status=Opportunity.Status.PUBLIEE,
        deadline__lt=today,
    ).update(status=Opportunity.Status.CLOTUREE)
    return {"closed_opportunities": expired_count}
