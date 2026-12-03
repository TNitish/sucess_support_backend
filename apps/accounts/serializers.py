from django.db import transaction
from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import User, UserProfile, Device
from .services import OTPService


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    full_name = serializers.CharField(source='profile.full_name', required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ('email', 'password', 'phone_number', 'full_name')

    def validate_email(self, value):
        return value.lower()

    def validate_phone_number(self, value):
        if value == "":
            return None
        return value

    @transaction.atomic
    def create(self, validated_data):
        profile_data = validated_data.pop('profile', {})
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.create(user=user, **profile_data)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=False)
    phone_number = serializers.CharField(required=False)
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        phone = attrs.get('phone_number')
        password = attrs.get('password')

        if not email and not phone:
            raise serializers.ValidationError('Email or phone number required')

        user_obj = None
        if email:
            user_obj = User.objects.filter(email__iexact=email).first()
        else:
            user_obj = User.objects.filter(phone_number=phone).first()

        if not user_obj:
            raise serializers.ValidationError('Invalid credentials')

        if not user_obj.is_active:
            raise serializers.ValidationError('Account is disabled')

        user = authenticate(email=user_obj.email, password=password)
        if not user:
            raise serializers.ValidationError('Invalid credentials')

        attrs['user'] = user
        return attrs


class OTPRequestSerializer(serializers.Serializer):
    identifier = serializers.CharField()
    channel = serializers.ChoiceField(choices=['email', 'sms'], default='email')


class OTPVerifySerializer(serializers.Serializer):
    identifier = serializers.CharField()
    otp = serializers.CharField(min_length=6, max_length=6)


class ProfileSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    phone_number = serializers.CharField(source='user.phone_number', read_only=True)
    referral_code = serializers.CharField(source='user.referral_code', read_only=True)

    class Meta:
        model = UserProfile
        fields = (
            'email', 'phone_number', 'full_name', 'profile_photo', 'age_range',
            'preferred_language', 'location', 'interests', 'goals',
            'notification_preferences', 'privacy_settings', 'is_onboarded',
            'referral_code', 'free_sessions_used'
        )
        read_only_fields = ('free_sessions_used',)


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(validators=[validate_password])


class DeviceRegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Device
        fields = ('device_id', 'push_token', 'platform')