import uuid
from django.db import models
from django.conf import settings

class CrisisResource(models.Model):
    country = models.CharField(max_length=50)
    helpline_number = models.CharField(max_length=20)
    helpline_name = models.CharField(max_length=100)
    website = models.URLField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Crisis Resources"

    def __str__(self):
        return f"{self.helpline_name} ({self.country})"


class SafetyAssessment(models.Model):
    RISK_LEVEL_CHOICES = [
        ('NORMAL', 'Normal'),
        ('DISTRESS', 'Emotional Distress'),
        ('HIGH_RISK', 'High Risk'),
        ('CRISIS', 'Crisis'),
    ]
    DETECTION_METHOD_CHOICES = [
        ('keyword', 'Keyword Matching'),
        ('ai', 'AI Detection'),
        ('rule', 'Rule Engine'),
    ]
    ESCALATION_STATUS_CHOICES = [
        ('none', 'None'),
        ('auto_response', 'Auto Response'),
        ('human_reviewed', 'Human Reviewed'),
        ('emergency_escalated', 'Emergency Escalated'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    conversation = models.ForeignKey('conversations.Conversation', on_delete=models.CASCADE, null=True, blank=True)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVEL_CHOICES)
    trigger_phrases = models.JSONField(default=list)
    detection_method = models.CharField(max_length=10, choices=DETECTION_METHOD_CHOICES)
    confidence_score = models.FloatField()
    action_taken = models.TextField()
    escalation_status = models.CharField(max_length=20, choices=ESCALATION_STATUS_CHOICES, default='none')

    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='safety_reviews')

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"SafetyAssessment {self.id} - {self.user.email}"