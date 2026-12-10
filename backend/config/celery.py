import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("prime_job_v2")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()

app.conf.beat_schedule = {
    "close-expired-opportunities-daily": {
        "task": "notifications.tasks.close_expired_opportunities_task",
        "schedule": crontab(hour=1, minute=0),
    },
}
