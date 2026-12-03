from django.urls import path
from . import views

urlpatterns = [
    path('wallet/', views.WalletBalanceView.as_view(), name='wallet-balance'),
    path('wallet/transactions/', views.TransactionListView.as_view(), name='transactions'),
    path('wallet/transactions/<uuid:id>/', views.TransactionDetailView.as_view(), name='transaction-detail'),
    path('wallet/packages/', views.CreditPackageListView.as_view(), name='credit-packages'),
    path('wallet/purchase/', views.PurchaseCreditsView.as_view(), name='purchase-credits'),
    path('wallet/apply-coupon/', views.ApplyCouponView.as_view(), name='apply-coupon'),
    path('wallet/refund/', views.RefundView.as_view(), name='refund'),
    path('wallet/referral/', views.ReferralBonusView.as_view(), name='referral-bonus'),
]