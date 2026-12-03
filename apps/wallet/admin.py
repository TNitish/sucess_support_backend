from django.contrib import admin
from .models import Wallet, WalletTransaction, CreditPackage, Coupon

@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = ('user', 'balance', 'locked_balance', 'updated_at')
    search_fields = ('user__email',)
    readonly_fields = ('created_at', 'updated_at')

@admin.register(WalletTransaction)
class WalletTransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'transaction_type', 'amount', 'direction', 'status', 'created_at')
    list_filter = ('direction', 'status', 'transaction_type')
    search_fields = ('user__email', 'reference_id', 'description')
    readonly_fields = ('id', 'created_at')

@admin.register(CreditPackage)
class CreditPackageAdmin(admin.ModelAdmin):
    list_display = ('name', 'credits', 'price', 'is_active', 'is_promotional')
    list_filter = ('is_active', 'is_promotional')
    search_fields = ('name',)

@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ('code', 'discount_type', 'discount_value', 'valid_from', 'valid_until', 'used_count')
    list_filter = ('is_active', 'discount_type')