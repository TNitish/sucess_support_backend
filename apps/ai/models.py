from django.db import models


class AIExpert(models.Model):
    PROVIDER_CHOICES = [
        ("openai", "OpenAI"),
        ("anthropic", "Anthropic"),
        ("gemini", "Gemini"),
    ]

    name = models.CharField(
        max_length=100,
    )

    slug = models.SlugField(
        unique=True,
    )

    description = models.TextField(
        blank=True,
    )

    system_prompt = models.TextField()

    model_config = models.JSONField(
        default=dict,
        blank=True,
    )

    credit_cost_per_session = models.PositiveIntegerField(
        default=5,
    )

    is_active = models.BooleanField(
        default=True,
        db_index=True,
    )

    categories_supported = models.ManyToManyField(
        "conversations.Category",
        blank=True,
        related_name="ai_experts",
        related_query_name="ai_expert",
    )

    order = models.PositiveIntegerField(
        default=0,
    )

    provider = models.CharField(
        max_length=20,
        choices=PROVIDER_CHOICES,
        default="openai",
    )

    provider_model = models.CharField(
        max_length=100,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "ai_experts"

        ordering = [
            "order",
            "name",
        ]

        indexes = [
            models.Index(
                fields=["is_active", "order"],
                name="ai_expert_active_order_idx",
            ),
            models.Index(
                fields=["provider"],
                name="ai_expert_provider_idx",
            ),
        ]

    def __str__(self):
        return self.name