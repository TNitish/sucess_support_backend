import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone

class FollowUpTemplate(models.Model):
    """Predefined templates for follow-up messages."""
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    message_template = models.TextField()  # with placeholders like {{user.name}}
    follow_up_type = models.CharField(max_length=20, choices=[
        ('AI', 'AI Message'),
        ('REMINDER', 'Reminder'),
        ('PROGRESS_CHECK', 'Progress Check'),
        ('EXPERT', 'Expert Follow-up'),
        ('GOAL_REVIEW', 'Goal Review'),
    ])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class FollowUp(models.Model):
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('DELIVERED', 'Delivered'),
        ('RESPONDED', 'Responded'),
        ('SKIPPED', 'Skipped'),
        ('CANCELLED', 'Cancelled'),
    ]
    FOLLOWUP_TYPES = [
        ('AI', 'AI Message'),
        ('REMINDER', 'Reminder'),
        ('PROGRESS_CHECK', 'Progress Check'),
        ('EXPERT', 'Expert Follow-up'),
        ('GOAL_REVIEW', 'Goal Review'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='followups')
    conversation = models.ForeignKey('conversations.Conversation', on_delete=models.CASCADE, null=True, blank=True)
    expert_session = models.ForeignKey('experts.ExpertSession', on_delete=models.CASCADE, null=True, blank=True)

    title = models.CharField(max_length=200)
    message_template = models.TextField()  # with placeholders
    message_rendered = models.TextField(blank=True)

    scheduled_for = models.DateTimeField(db_index=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    responded_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='SCHEDULED')
    follow_up_type = models.CharField(max_length=20, choices=FOLLOWUP_TYPES)

    response_needed = models.BooleanField(default=False)
    user_response = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_for']
        indexes = [
            models.Index(fields=['user', 'scheduled_for']),
            models.Index(fields=['status', 'scheduled_for']),
        ]

    def __str__(self):
        return f"FollowUp {self.id} for {self.user.email}"