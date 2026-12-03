import uuid
from django.db import models
from django.conf import settings

class NotificationPreference(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_prefs')

    # By type
    follow_up = models.BooleanField(default=True)
    expert_availability = models.BooleanField(default=True)
    session_reminder = models.BooleanField(default=True)
    comeback_reminder = models.BooleanField(default=True)
    order_update = models.BooleanField(default=True)
    wallet_transaction = models.BooleanField(default=True)
    referral_reward = models.BooleanField(default=True)
    promotional = models.BooleanField(default=False)

    # By channel
    push = models.BooleanField(default=True)
    email = models.BooleanField(default=True)
    sms = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Preferences for {self.user.email}"


class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('FOLLOW_UP', 'Follow-up'),
        ('EXPERT_AVAILABILITY', 'Expert Availability'),
        ('SESSION_REMINDER', 'Session Reminder'),
        ('COMEBACK_REMINDER', 'Comeback Reminder'),
        ('ORDER_UPDATE', 'Order Update'),
        ('WALLET_TRANSACTION', 'Wallet Transaction'),
        ('REFERRAL_REWARD', 'Referral Reward'),
        ('SYSTEM', 'System'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=30, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    body = models.TextField()
    data = models.JSONField(default=dict)
    is_read = models.BooleanField(default=False)
    is_delivered = models.BooleanField(default=False)
    delivery_methods = models.JSONField(default=list)  # ['push', 'email', 'sms']

    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['is_read']),
        ]

    def __str__(self):
        return f"{self.title} for {self.user.email}"