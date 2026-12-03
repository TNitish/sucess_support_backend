from rest_framework import serializers
from django.utils import timezone
from .models import Expert, ExpertAvailability, ExpertSession, ExpertReview, ExpertCategory
from apps.accounts.serializers import ProfileSerializer  # unused, can be removed

class ExpertCategorySerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    sub_category_name = serializers.CharField(source='sub_category.name', read_only=True, allow_null=True)

    class Meta:
        model = ExpertCategory
        fields = ('id', 'category', 'category_name', 'sub_category', 'sub_category_name', 'expertise_level')
        read_only_fields = ('id', 'category_name', 'sub_category_name')


class ExpertAvailabilitySerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpertAvailability
        fields = ('id', 'day_of_week', 'start_time', 'end_time', 'is_recurring', 'date', 'is_available')
        read_only_fields = ('id',)


class ExpertSerializer(serializers.ModelSerializer):
    availability = ExpertAvailabilitySerializer(many=True, read_only=True)
    category_expertise = ExpertCategorySerializer(many=True, source='expertcategory_set', read_only=True)

    class Meta:
        model = Expert
        fields = (
            'id', 'full_name', 'bio', 'profile_photo', 'expertise', 'experience_years',
            'qualifications', 'verification_status', 'languages', 'price_per_session', 'session_duration_minutes',
            'rating', 'total_reviews', 'total_sessions', 'response_rate', 'is_available',
            'availability', 'category_expertise'
        )
        read_only_fields = (
            'id', 'verification_status', 'rating', 'total_reviews', 'total_sessions',
            'response_rate', 'is_available', 'availability', 'category_expertise'
        )


class ExpertDetailSerializer(ExpertSerializer):
    class Meta(ExpertSerializer.Meta):
        fields = ExpertSerializer.Meta.fields + ('created_at', 'updated_at')
        read_only_fields = ExpertSerializer.Meta.read_only_fields + ('created_at', 'updated_at')


class ExpertApplySerializer(serializers.ModelSerializer):
    category_expertise = ExpertCategorySerializer(many=True, required=False)

    class Meta:
        model = Expert
        fields = (
            'full_name', 'bio', 'profile_photo', 'expertise', 'experience_years',
            'qualifications', 'languages', 'price_per_session', 'session_duration_minutes',
            'category_expertise'
        )

    def create(self, validated_data):
        category_data = validated_data.pop('category_expertise', [])
        expert = Expert.objects.create(**validated_data)
        for cat in category_data:
            ExpertCategory.objects.create(expert=expert, **cat)
        return expert


class ExpertSessionSerializer(serializers.ModelSerializer):
    expert_name = serializers.CharField(source='expert.full_name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = ExpertSession
        fields = '__all__'
        read_only_fields = (
            'id', 'expert', 'user', 'status', 'credits_charged', 'expert_earnings',
            'matched_by', 'match_score', 'actual_start', 'actual_end',
            'created_at', 'updated_at'
        )


class ExpertSessionCreateSerializer(serializers.ModelSerializer):
    expert = serializers.PrimaryKeyRelatedField(
        queryset=Expert.objects.filter(status='active', verification_status='verified', is_available=True)
    )

    class Meta:
        model = ExpertSession
        fields = ('expert', 'scheduled_start', 'scheduled_end', 'title', 'notes')

    def validate(self, data):
        expert = data['expert']
        scheduled_start = data['scheduled_start']
        scheduled_end = data['scheduled_end']
        if scheduled_end <= scheduled_start:
            raise serializers.ValidationError("scheduled_end must be after scheduled_start")
        if scheduled_start < timezone.now():
            raise serializers.ValidationError("scheduled_start must be in the future")
        # TODO: add proper availability overlap check
        return data


class ExpertReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = ExpertReview
        fields = '__all__'
        read_only_fields = (
            'id', 'user', 'expert', 'session', 'moderation_status', 'is_moderated',
            'created_at', 'updated_at'
        )


class MatchRequestSerializer(serializers.Serializer):
    category_slug = serializers.CharField()
    sub_category_slug = serializers.CharField(required=False, allow_blank=True)
    problem_text = serializers.CharField(required=False, allow_blank=True)
    limit = serializers.IntegerField(default=5, min_value=1, max_value=10)


class MatchResultSerializer(ExpertSerializer):
    match_score = serializers.FloatField(read_only=True)

    class Meta(ExpertSerializer.Meta):
        fields = ExpertSerializer.Meta.fields + ('match_score',)