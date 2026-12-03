from celery import shared_task
from .services import NotificationService

@shared_task
def send_notification_task(user_id, notification_type, title, body, data=None, delivery_methods=None):
    """Celery task to send notification asynchronously."""
    from django.contrib.auth import get_user_model
    User = get_user_model()
    user = User.objects.get(id=user_id)
    NotificationService.send_notification(user, notification_type, title, body, data, delivery_methods)