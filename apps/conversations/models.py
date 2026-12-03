import uuid

from django.conf import settings
from django.db import models


class Category(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    name = models.CharField(
        max_length=100,
        unique=True,
    )

    slug = models.SlugField(
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    icon = models.CharField(
        max_length=100,
        blank=True,
    )

    order = models.PositiveIntegerField(
        default=0,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "categories"
        ordering = ["order", "name"]
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class SubCategory(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="subcategories",
    )

    name = models.CharField(
        max_length=100,
    )

    slug = models.SlugField()

    description = models.TextField(
        blank=True,
    )

    is_active = models.BooleanField(
        default=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "subcategories"

        constraints = [
            models.UniqueConstraint(
                fields=["category", "slug"],
                name="unique_subcategory_category_slug",
            )
        ]

        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.category.name} - {self.name}"


class Conversation(models.Model):
    STATUS_CHOICES = [
        ("active", "Active"),
        ("paused", "Paused"),
        ("completed", "Completed"),
        ("archived", "Archived"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="conversations",
    )

    ai_expert = models.ForeignKey(
        "ai.AIExpert",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )

    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )

    sub_category = models.ForeignKey(
        SubCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
        db_index=True,
    )

    message_count = models.PositiveIntegerField(
        default=0,
    )

    last_message_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    free_session_used = models.BooleanField(
        default=False,
    )

    credits_charged = models.PositiveIntegerField(
        default=0,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "conversations"

        indexes = [
            models.Index(
                fields=["user", "status"],
                name="conversation_user_status_idx",
            ),
            models.Index(
                fields=["created_at"],
                name="conversation_created_idx",
            ),
            models.Index(
                fields=["last_message_at"],
                name="conversation_last_msg_idx",
            ),
        ]

        ordering = ["-created_at"]

    def __str__(self):
        return f"Conversation {self.id}"


class Message(models.Model):
    SENDER_CHOICES = [
        ("user", "User"),
        ("ai", "AI"),
        ("system", "System"),
    ]

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )

    sender = models.CharField(
        max_length=10,
        choices=SENDER_CHOICES,
    )

    content = models.TextField()

    metadata = models.JSONField(
        default=dict,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    is_read = models.BooleanField(
        default=False,
    )

    class Meta:
        db_table = "messages"

        indexes = [
            models.Index(
    fields=["conversation", "created_at"],
    name="msg_conv_created_idx",
),
            models.Index(
                fields=["conversation", "is_read"],
                name="message_unread_idx",
            ),
        ]

        ordering = ["created_at"]

    def __str__(self):
        return f"{self.sender} - {self.id}"


class ConversationAnalysis(models.Model):
    URGENCY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
    ]

    SAFETY_RISK_CHOICES = [
        ("normal", "Normal"),
        ("distress", "Distress"),
        ("crisis", "Crisis"),
    ]

    conversation = models.OneToOneField(
        Conversation,
        on_delete=models.CASCADE,
        related_name="analysis",
    )

    emotion = models.CharField(
        max_length=50,
        blank=True,
    )

    urgency = models.CharField(
        max_length=10,
        choices=URGENCY_CHOICES,
        default="medium",
    )

    goal = models.CharField(
        max_length=100,
        blank=True,
    )

    needs = models.JSONField(
        default=list,
        blank=True,
    )

    recommended_actions = models.JSONField(
        default=list,
        blank=True,
    )

    safety_risk = models.CharField(
        max_length=10,
        choices=SAFETY_RISK_CHOICES,
        default="normal",
    )

    sentiment_score = models.FloatField(
        null=True,
        blank=True,
    )

    topics = models.JSONField(
        default=list,
        blank=True,
    )

    suggested_expert_type = models.CharField(
        max_length=50,
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "conversation_analysis"

    def __str__(self):
        return f"Analysis for {self.conversation.id}"