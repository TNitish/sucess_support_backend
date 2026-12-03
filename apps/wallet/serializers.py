from rest_framework import serializers
from .models import Wallet, WalletTransaction, CreditPackage, Coupon

class WalletSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wallet
        fields = ('balance', 'locked_balance', 'created_at', 'updated_at')


class WalletTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = WalletTransaction
        fields = '__all__'
        read_only_fields = ('id', 'created_at')


class CreditPackageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditPackage
        fields = '__all__'


class PurchaseCreditsSerializer(serializers.Serializer):
    package_id = serializers.UUIDField()
    coupon_code = serializers.CharField(required=False)


class ApplyCouponSerializer(serializers.Serializer):
    coupon_code = serializers.CharField()
    package_id = serializers.UUIDField()


class RefundSerializer(serializers.Serializer):
    transaction_id = serializers.UUIDField()