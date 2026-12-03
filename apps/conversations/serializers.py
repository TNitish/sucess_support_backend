from rest_framework import serializers

from .models import (
    Category,
    SubCategory,
    Conversation,
    Message,
    ConversationAnalysis,
)

from apps.ai.models import AIExpert


class SubCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SubCategory
        fields = (
            "id",
            "name",
            "slug",
            "description",
        )


class CategorySerializer(serializers.ModelSerializer):
    subcategories = SubCategorySerializer(
        many=True,
        read_only=True
    )

    class Meta:
        model = Category
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "icon",
            "order",
            "subcategories",
        )


class AIExpertSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIExpert
        fields = (
            "id",
            "name",
            "slug",
            "description",
            "system_prompt",
            "credit_cost_per_session",
            "provider",
            "provider_model",
            "is_active",
            "order",
        )


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = (
            "id",
            "sender",
            "content",
            "metadata",
            "created_at",
            "is_read",
        )


class ConversationAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = ConversationAnalysis
        fields = "__all__"
        read_only_fields = (
            "conversation",
        )


class ConversationSerializer(serializers.ModelSerializer):
    messages = MessageSerializer(
        many=True,
        read_only=True,
        source="message_set",
    )

    analysis = ConversationAnalysisSerializer(
        read_only=True
    )

    class Meta:
        model = Conversation
        fields = (
            "id",
            "ai_expert_type",
            "category",
            "sub_category",
            "status",
            "message_count",
            "created_at",
            "updated_at",
            "last_message_at",
            "free_session_used",
            "credits_charged",
            "messages",
            "analysis",
        )


class StartConversationSerializer(serializers.Serializer):
    ai_expert_slug = serializers.SlugField()

    category_id = serializers.UUIDField(
        required=False,
        allow_null=True,
    )

    sub_category_id = serializers.UUIDField(
        required=False,
        allow_null=True,
    )


class SendMessageSerializer(serializers.Serializer):
    content = serializers.CharField(
        required=True,
        allow_blank=False,
    )