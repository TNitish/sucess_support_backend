import uuid
from decimal import Decimal
from django.db import transaction as db_transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from .models import Wallet, WalletTransaction, CreditPackage, Coupon
from core.exceptions import InsufficientCreditsError

class WalletService:
    @staticmethod
    def get_wallet(user):
        wallet, _ = Wallet.objects.get_or_create(user=user)
        return wallet

    @staticmethod
    def credit_wallet(user, amount, transaction_type, reference_id=None, reference_type=None, description="", metadata=None):
        """Add credits to user's wallet with transaction record."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        with db_transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(user=user)
            balance_before = wallet.balance
            wallet.balance += amount
            wallet.save(update_fields=['balance'])
            # Create transaction
            tx = WalletTransaction.objects.create(
                user=user,
                transaction_type=transaction_type,
                amount=amount,
                direction='CREDIT',
                balance_before=balance_before,
                balance_after=wallet.balance,
                reference_id=reference_id,
                reference_type=reference_type,
                description=description,
                metadata=metadata or {},
                status='COMPLETED',
                completed_at=timezone.now()
            )
            return tx

    @staticmethod
    def debit_wallet(user, amount, transaction_type, reference_id=None, reference_type=None, description="", metadata=None):
        """Debit credits from user's wallet with transaction record."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        with db_transaction.atomic():
            wallet = Wallet.objects.select_for_update().get(user=user)
            if wallet.balance < amount:
                raise InsufficientCreditsError(f"Insufficient credits. Required: {amount}, Available: {wallet.balance}")
            balance_before = wallet.balance
            wallet.balance -= amount
            wallet.save(update_fields=['balance'])
            tx = WalletTransaction.objects.create(
                user=user,
                transaction_type=transaction_type,
                amount=amount,
                direction='DEBIT',
                balance_before=balance_before,
                balance_after=wallet.balance,
                reference_id=reference_id,
                reference_type=reference_type,
                description=description,
                metadata=metadata or {},
                status='COMPLETED',
                completed_at=timezone.now()
            )
            return tx

    @staticmethod
    def purchase_credits(user, package_id, coupon_code=None):
        """
        Create a purchase order; in real scenario, integrate with payment gateway.
        For MVP, we'll just credit directly (simulate payment).
        """
        package = CreditPackage.objects.get(id=package_id, is_active=True)
        total_price = package.price
        bonus = package.bonus_credits

        # Apply coupon if provided
        if coupon_code:
            coupon = Coupon.objects.filter(code=coupon_code, is_active=True).first()
            if coupon and coupon.valid_from <= timezone.now() <= coupon.valid_until:
                # Check usage limits
                if coupon.max_uses is None or coupon.used_count < coupon.max_uses:
                    # Check user usage limit (simplified: we don't track per user yet)
                    if coupon.discount_type == 'percentage':
                        discount = (total_price * coupon.discount_value) / 100
                    else:
                        discount = coupon.discount_value
                    total_price -= discount
                    coupon.used_count += 1
                    coupon.save(update_fields=['used_count'])

        # Credit the wallet
        total_credits = package.credits + bonus
        tx = WalletService.credit_wallet(
            user,
            total_credits,
            'CREDIT_PURCHASE',
            reference_id=str(package.id),
            reference_type='credit_package',
            description=f"Purchased {package.name} ({total_credits} credits) for {total_price} {package.currency}",
            metadata={'package_id': str(package.id), 'price': str(total_price), 'bonus': bonus}
        )
        return tx

    @staticmethod
    def apply_coupon(coupon_code, package_id):
        """Validate coupon and return discount amount."""
        package = CreditPackage.objects.get(id=package_id, is_active=True)
        coupon = Coupon.objects.filter(code=coupon_code, is_active=True).first()
        if not coupon:
            raise ValidationError("Invalid coupon code")
        if not (coupon.valid_from <= timezone.now() <= coupon.valid_until):
            raise ValidationError("Coupon expired")
        if coupon.max_uses is not None and coupon.used_count >= coupon.max_uses:
            raise ValidationError("Coupon usage limit reached")
        # Check minimum purchase
        if package.price < coupon.minimum_purchase:
            raise ValidationError(f"Minimum purchase of {coupon.minimum_purchase} required")
        discount = 0
        if coupon.discount_type == 'percentage':
            discount = (package.price * coupon.discount_value) / 100
        else:
            discount = coupon.discount_value
        return discount

    @staticmethod
    def refund_transaction(tx_id, user):
        """Refund a transaction by creating a reversing transaction."""
        tx = WalletTransaction.objects.get(id=tx_id, user=user, status='COMPLETED')
        if tx.direction == 'DEBIT':
            # Refund the amount
            return WalletService.credit_wallet(
                user,
                tx.amount,
                'REFUND',
                reference_id=str(tx.id),
                reference_type='wallet_transaction',
                description=f"Refund for {tx.transaction_type}: {tx.description}",
                metadata={'refunded_tx_id': str(tx.id)}
            )
        else:
            raise ValueError("Only debit transactions can be refunded")