import random
import string
import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")

        email = self.normalize_email(email).lower()

        user = self.model(
            email=email,
            **extra_fields,
        )

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_verified", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True")

        return self.create_user(
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    email = models.EmailField(
        unique=True,
        db_index=True,
    )

    phone_number = models.CharField(
        max_length=17,  # increased from 15 to match regex
        unique=True,
        null=True,
        blank=True,
        validators=[
            RegexValidator(
                regex=r"^\+?1?\d{9,15}$",
                message="Enter a valid phone number.",
            )
        ],
    )

    is_active = models.BooleanField(default=True)
    is_verified = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)

    date_joined = models.DateTimeField(default=timezone.now)
    last_login = models.DateTimeField(null=True, blank=True)

    referral_code = models.CharField(
        max_length=8,
        unique=True,
        blank=True,
        db_index=True,
    )

    token_version = models.PositiveIntegerField(default=0)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "users"
        ordering = ["-date_joined"]

    def save(self, *args, **kwargs):
        if self.phone_number == "":
            self.phone_number = None
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"phone_number"}

        if not self.referral_code:
            self.referral_code = self.generate_referral_code()
            if kwargs.get("update_fields") is not None:
                kwargs["update_fields"] = set(kwargs["update_fields"]) | {"referral_code"}

        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = list(kwargs["update_fields"])

        super().save(*args, **kwargs)

    @staticmethod
    def generate_referral_code():
        while True:
            code = "".join(
                random.choices(
                    string.ascii_uppercase + string.digits,
                    k=8,
                )
            )

            if not User.objects.filter(referral_code=code).exists():
                return code

    def __str__(self):
        return self.email


class UserProfile(models.Model):
    AGE_RANGES = [
        ("18-24", "18-24"),
        ("25-34", "25-34"),
        ("35-44", "35-44"),
        ("45-54", "45-54"),
        ("55+", "55+"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )

    full_name = models.CharField(
        max_length=200,
        blank=True,
    )

    profile_photo = models.URLField(
        null=True,
        blank=True,
    )

    age_range = models.CharField(
        max_length=5,
        choices=AGE_RANGES,
        null=True,
        blank=True,
    )

    preferred_language = models.CharField(
        max_length=10,
        default="en",
    )

    location = models.CharField(
        max_length=100,
        blank=True,
    )

    interests = models.JSONField(
        default=list,
        blank=True,
    )

    goals = models.JSONField(
        default=list,
        blank=True,
    )

    notification_preferences = models.JSONField(
        default=dict,
        blank=True,
    )

    privacy_settings = models.JSONField(
        default=dict,
        blank=True,
    )

    is_onboarded = models.BooleanField(default=False)

    free_sessions_used = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profiles"

    def __str__(self):
        return f"Profile of {self.user.email}"


class Device(models.Model):
    PLATFORM_CHOICES = [
        ("ios", "iOS"),
        ("android", "Android"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="devices",
    )
    device_id = models.CharField(max_length=255)
    push_token = models.CharField(max_length=255, blank=True, null=True)
    platform = models.CharField(max_length=10, choices=PLATFORM_CHOICES)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "devices"
        unique_together = ("user", "device_id")

    def __str__(self):
        return f"{self.user.email} - {self.device_id}"