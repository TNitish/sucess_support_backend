import uuid
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator

class Wallet(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wallet')
    balance = models.IntegerField(default=0)  # credits
    locked_balance = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Wallet of {self.user.email} - {self.balance} credits"


class WalletTransaction(models.Model):
    TRANSACTION_TYPES = [
        ('CREDIT_PURCHASE', 'Credit Purchase'),
        ('AI_SESSION', 'AI Session'),
        ('EXPERT_SESSION', 'Expert Session'),
        ('FOLLOWUP', 'Follow-up'),
        ('PRODUCT_PURCHASE', 'Product Purchase'),
        ('REFUND', 'Refund'),
        ('BONUS', 'Bonus'),
        ('REFERRAL', 'Referral'),
        ('ADMIN_ADJUSTMENT', 'Admin Adjustment'),
    ]
    DIRECTION_CHOICES = [
        ('CREDIT', 'Credit'),
        ('DEBIT', 'Debit'),
    ]
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('COMPLETED', 'Completed'),
        ('FAILED', 'Failed'),
        ('CANCELLED', 'Cancelled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPES)
    amount = models.IntegerField()
    direction = models.CharField(max_length=6, choices=DIRECTION_CHOICES)
    balance_before = models.IntegerField()
    balance_after = models.IntegerField()
    reference_id = models.CharField(max_length=255, null=True, blank=True)
    reference_type = models.CharField(max_length=50, null=True, blank=True)
    description = models.TextField()
    metadata = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
        ]

    def __str__(self):
        return f"{self.direction} {self.amount} credits - {self.transaction_type}"


class CreditPackage(models.Model):
    name = models.CharField(max_length=100)
    credits = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(default='INR', max_length=3)
    is_active = models.BooleanField(default=True)
    is_promotional = models.BooleanField(default=False)
    bonus_credits = models.IntegerField(default=0)
    description = models.TextField(blank=True)
    display_order = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['display_order']

    def __str__(self):
        return f"{self.name} - {self.credits} credits for {self.price} {self.currency}"


class Coupon(models.Model):
    DISCOUNT_TYPE_CHOICES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed'),
    ]

    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=10, choices=DISCOUNT_TYPE_CHOICES)
    discount_value = models.IntegerField()  # percentage or fixed amount in currency units (paise or cents)
    minimum_purchase = models.IntegerField(default=0)  # in currency units
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    max_uses = models.IntegerField(null=True, blank=True)
    used_count = models.IntegerField(default=0)
    user_usage_limit = models.IntegerField(default=1)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.code