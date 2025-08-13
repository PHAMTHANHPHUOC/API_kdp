from __future__ import absolute_import
from celery import Celery
from django.conf import settings


app = Celery('newmoon')

app.config_from_object('django.conf:settings', namespace="CELERY")
app.autodiscover_tasks(lambda: settings.INSTALLED_APPS)

app.conf.task_routes = {
    "celery.backend_cleanup": {"queue": "hard"},
}

# app.conf.beat_schedule = {
#     # Executes every morning at 7:00 a.m.
#     'add-every-morning': {
#         'task': 'kdp.tasks.read_kdp_email',
#         'schedule': 60, #crontab(hour=7, minute=0),
#     },
# }
