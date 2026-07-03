from celery import Celery
from celery.schedules import crontab

from app.config import settings

app = Celery("digital_child", broker=settings.redis_url,
             backend=settings.redis_url, include=["app.workers.tasks"])

app.conf.timezone = "UTC"
app.conf.task_soft_time_limit = 1800
app.conf.task_always_eager = settings.celery_eager  # mode démo : inline, sans worker

_cron = settings.self_report_cron.split()
app.conf.beat_schedule = {
    "learning-cycle": {
        "task": "app.workers.tasks.run_learning_cycle",
        "schedule": settings.loop_minutes * 60.0,
    },
    "self-report": {
        "task": "app.workers.tasks.nightly_self_report",
        "schedule": crontab(minute=_cron[0], hour=_cron[1]),
    },
}
