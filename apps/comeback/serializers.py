from rest_framework import serializers
from .models import ComebackPlan, ComebackTask
from apps.conversations.models import Conversation


class ComebackTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = ComebackTask
        fields = (
            'id',
            'title',
            'description',
            'status',
            'priority',
            'due_date',
            'section',
            'created_at',
            'updated_at',
            'completed_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at', 'completed_at')


class ComebackPlanSerializer(serializers.ModelSerializer):
    tasks = ComebackTaskSerializer(many=True, read_only=True)
    category_name = serializers.SerializerMethodField()
    conversation_id = serializers.SerializerMethodField()

    class Meta:
        model = ComebackPlan
        fields = (
            'id',
            'title',
            'description',
            'category',
            'category_name',
            'conversation',
            'conversation_id',
            'status',
            'started_at',
            'completed_at',
            'data',
            'tasks',
            'created_at',
            'updated_at',
        )
        read_only_fields = (
            'id',
            'started_at',
            'completed_at',
            'created_at',
            'updated_at',
            'data',
            'tasks',
            'conversation',
        )

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None

    def get_conversation_id(self, obj):
        return str(obj.conversation.id) if obj.conversation else None

    def validate(self, attrs):
        # Block any modification once a plan is completed
        if self.instance and self.instance.status == 'completed':
            raise serializers.ValidationError(
                "Completed plans cannot be modified."
            )
        return attrs


class GeneratePlanSerializer(serializers.Serializer):
    """
    Used when generating a plan from a conversation.
    Validates conversation ownership when a body payload is provided.
    """
    conversation_id = serializers.UUIDField()

    def validate_conversation_id(self, value):
        try:
            conv = Conversation.objects.get(id=value)
        except Conversation.DoesNotExist:
            raise serializers.ValidationError("Conversation not found.")
        request = self.context.get('request')
        if request and conv.user != request.user:
            raise serializers.ValidationError(
                "You do not have access to this conversation."
            )
        return value