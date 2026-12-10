from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone


@shared_task
def send_email_notification_task(recipient_email: str, subject: str, message: str):
    """Envoie une notification par email en tâche de fond Celery."""
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[recipient_email],
        fail_silently=True,
    )


@shared_task
def close_expired_opportunities_task():
    """Clôture automatiquement les offres dont la date limite est dépassée."""
    from opportunities.models import Opportunity

    today = timezone.localdate()
    expired_count = Opportunity.objects.filter(
        status=Opportunity.Status.PUBLIEE,
        deadline__lt=today,
    ).update(status=Opportunity.Status.CLOTUREE)
    return {"closed_opportunities": expired_count}
