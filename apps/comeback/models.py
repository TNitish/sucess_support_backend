import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.utils import timezone


class ComebackPlan(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comeback_plans',
    )
    conversation = models.ForeignKey(
        'conversations.Conversation',
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='comeback_plans',
    )
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(
        'conversations.Category',
        on_delete=models.SET_NULL,
        null=True, blank=True,
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    data = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Plan {self.title} - {self.user.email}"

    def save(self, *args, **kwargs):
        # Auto-manage completed_at based on status
        if self.status == 'completed' and self.completed_at is None:
            self.completed_at = timezone.now()
        elif self.status != 'completed':
            self.completed_at = None

        # Ensure updated_at persists when update_fields is used
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            update_fields = set(update_fields)
            if 'completed_at' not in update_fields and self.completed_at is not None:
                # If we programmatically changed completed_at, persist it
                update_fields.add('completed_at')
            update_fields.add('updated_at')
            kwargs['update_fields'] = update_fields

        super().save(*args, **kwargs)


class ComebackTask(models.Model):
    STATUS_CHOICES = [
        ('TODO', 'Todo'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('SKIPPED', 'Skipped'),
    ]

    SECTION_CHOICES = [
        ('today', 'Today'),
        ('this_week', 'This Week'),
        ('longer_term', 'Longer Term'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    plan = models.ForeignKey(ComebackPlan, on_delete=models.CASCADE, related_name='tasks')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='TODO')
    priority = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    due_date = models.DateField(null=True, blank=True)
    section = models.CharField(max_length=20, choices=SECTION_CHOICES)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-priority', 'due_date']

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Auto-manage completed_at based on status
        if self.status == 'COMPLETED' and self.completed_at is None:
            self.completed_at = timezone.now()
        elif self.status != 'COMPLETED':
            self.completed_at = None

        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            update_fields = set(update_fields)
            if 'completed_at' not in update_fields and self.completed_at is not None:
                update_fields.add('completed_at')
            update_fields.add('updated_at')
            kwargs['update_fields'] = update_fields

        super().save(*args, **kwargs)