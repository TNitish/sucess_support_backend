import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Q, UniqueConstraint

class Expert(models.Model):
    VERIFICATION_STATUS = [
        ('unverified', 'Unverified'),
        ('pending', 'Pending Verification'),
        ('verified', 'Verified'),
        ('rejected', 'Rejected'),
    ]
    EXPERT_STATUS = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('suspended', 'Suspended'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='expert')
    full_name = models.CharField(max_length=200)
    bio = models.TextField()
    profile_photo = models.URLField(null=True, blank=True)
    expertise = models.TextField()
    experience_years = models.IntegerField()
    qualifications = models.JSONField(default=list)  # list of dicts
    verification_status = models.CharField(max_length=20, choices=VERIFICATION_STATUS, default='unverified')
    languages = models.JSONField(default=list)
    price_per_session = models.IntegerField(default=0)
    session_duration_minutes = models.IntegerField(default=30)

    rating = models.FloatField(default=0.0)
    total_reviews = models.IntegerField(default=0)
    total_sessions = models.IntegerField(default=0)
    response_rate = models.FloatField(default=0.0)
    response_time_hours = models.FloatField(null=True, blank=True)

    is_available = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=EXPERT_STATUS, default='active')
    categories = models.ManyToManyField('conversations.Category', through='ExpertCategory')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name


class ExpertCategory(models.Model):
    expert = models.ForeignKey(Expert, on_delete=models.CASCADE)
    category = models.ForeignKey('conversations.Category', on_delete=models.CASCADE)
    sub_category = models.ForeignKey('conversations.SubCategory', on_delete=models.CASCADE, null=True, blank=True)
    expertise_level = models.IntegerField(default=1)  # 1-5

    class Meta:
        constraints = [
            UniqueConstraint(
                fields=['expert', 'category', 'sub_category'],
                condition=Q(sub_category__isnull=False),
                name='unique_expert_category_subcategory'
            ),
            UniqueConstraint(
                fields=['expert', 'category'],
                condition=Q(sub_category__isnull=True),
                name='unique_expert_category_null_subcategory'
            ),
        ]


class ExpertAvailability(models.Model):
    DAYS = [(i, ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'][i]) for i in range(7)]

    expert = models.ForeignKey(Expert, on_delete=models.CASCADE, related_name='availabilities')
    day_of_week = models.IntegerField(choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_recurring = models.BooleanField(default=True)
    date = models.DateField(null=True, blank=True)  # for one-off
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return f"{self.expert.full_name} - {self.get_day_of_week_display()} {self.start_time}-{self.end_time}"


class ExpertSession(models.Model):
    SESSION_STATUS = [
        ('REQUESTED', 'Requested'),
        ('ACCEPTED', 'Accepted'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('EXPIRED', 'Expired'),
        ('DISPUTED', 'Disputed'),
    ]
    MATCHED_BY = [
        ('system', 'System'),
        ('user', 'User'),
        ('admin', 'Admin'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    expert = models.ForeignKey(Expert, on_delete=models.CASCADE, related_name='sessions')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='expert_sessions')

    status = models.CharField(max_length=20, choices=SESSION_STATUS, default='REQUESTED')
    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()
    actual_start = models.DateTimeField(null=True, blank=True)
    actual_end = models.DateTimeField(null=True, blank=True)

    credits_charged = models.IntegerField()
    expert_earnings = models.IntegerField()

    title = models.CharField(max_length=200)
    notes = models.TextField(blank=True)

    matched_by = models.CharField(max_length=10, choices=MATCHED_BY, default='system')
    match_score = models.FloatField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Session {self.id} - {self.user.email} with {self.expert.full_name}"


class ExpertReview(models.Model):
    MODERATION_STATUS = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]

    session = models.OneToOneField(ExpertSession, on_delete=models.CASCADE, related_name='review')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    expert = models.ForeignKey(Expert, on_delete=models.CASCADE, related_name='reviews')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)], validators=[MinValueValidator(1), MaxValueValidator(5)])
    comment = models.TextField(blank=True)
    is_public = models.BooleanField(default=True)
    is_moderated = models.BooleanField(default=False)
    moderation_status = models.CharField(max_length=10, choices=MODERATION_STATUS, default='pending')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Review for {self.expert.full_name} by {self.user.email}"