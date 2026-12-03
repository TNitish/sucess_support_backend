from rest_framework import serializers
from .models import FollowUp, FollowUpTemplate

class FollowUpTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = FollowUpTemplate
        fields = '__all__'


class FollowUpSerializer(serializers.ModelSerializer):
    class Meta:
        model = FollowUp
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'delivered_at', 'responded_at', 'message_rendered')


class ScheduleFollowUpSerializer(serializers.Serializer):
    follow_up_type = serializers.ChoiceField(choices=FollowUp.FOLLOWUP_TYPES)
    scheduled_for = serializers.DateTimeField()
    title = serializers.CharField(max_length=200)
    message_template = serializers.CharField()
    conversation = serializers.UUIDField(required=False)
    expert_session = serializers.UUIDField(required=False)
    response_needed = serializers.BooleanField(default=False)


class RespondFollowUpSerializer(serializers.Serializer):
    response = serializers.CharField()