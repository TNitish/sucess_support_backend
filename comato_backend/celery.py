# In comato_backend/celery.py
from celery.schedules import crontab

app.conf.beat_schedule = {
    'deliver-followups': {
        'task': 'apps.followups.tasks.check_and_deliver_due_followups',
        'schedule': crontab(minute='*/15'),  # run every 15 minutes
    },
}