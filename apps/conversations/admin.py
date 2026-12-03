from django.contrib import admin

from .models import (
    Category,
    SubCategory,
    Conversation,
    Message,
    ConversationAnalysis,
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "is_active",
        "order",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name",
        "slug",
    )

    ordering = (
        "order",
        "name",
    )


@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "category",
        "slug",
        "is_active",
    )

    list_filter = (
        "category",
        "is_active",
    )

    search_fields = (
        "name",
        "slug",
        "category__name",
    )


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "ai_expert",
        "category",
        "status",
        "message_count",
        "credits_charged",
        "created_at",
    )

    list_filter = (
        "status",
        "ai_expert",
        "category",
        "created_at",
    )

    search_fields = (
        "id",
        "user__email",
        "ai_expert__name",
    )

    readonly_fields = (
        "id",
        "message_count",
        "created_at",
        "updated_at",
        "last_message_at",
    )

    ordering = (
        "-created_at",
    )


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "sender",
        "is_read",
        "created_at",
    )

    list_filter = (
        "sender",
        "is_read",
        "created_at",
    )

    search_fields = (
        "content",
        "conversation__id",
        "conversation__user__email",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    ordering = (
        "-created_at",
    )


@admin.register(ConversationAnalysis)
class ConversationAnalysisAdmin(admin.ModelAdmin):
    list_display = (
        "conversation",
        "emotion",
        "urgency",
        "safety_risk",
        "sentiment_score",
        "created_at",
    )

    list_filter = (
        "urgency",
        "safety_risk",
        "created_at",
    )

    search_fields = (
        "conversation__id",
        "conversation__user__email",
        "emotion",
        "goal",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )