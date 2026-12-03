from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from .models import Wallet, WalletTransaction, CreditPackage, Coupon
from .serializers import (
    WalletSerializer, WalletTransactionSerializer, CreditPackageSerializer,
    PurchaseCreditsSerializer, ApplyCouponSerializer, RefundSerializer
)
from .services import WalletService

class WalletBalanceView(generics.RetrieveAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = WalletSerializer

    def get_object(self):
        return WalletService.get_wallet(self.request.user)


class TransactionListView(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = WalletTransactionSerializer

    def get_queryset(self):
        return WalletTransaction.objects.filter(user=self.request.user)


class TransactionDetailView(generics.RetrieveAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = WalletTransactionSerializer

    def get_queryset(self):
        return WalletTransaction.objects.filter(user=self.request.user)


class CreditPackageListView(generics.ListAPIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = CreditPackageSerializer
    queryset = CreditPackage.objects.filter(is_active=True)


class PurchaseCreditsView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=PurchaseCreditsSerializer)
    def post(self, request):
        serializer = PurchaseCreditsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            tx = WalletService.purchase_credits(
                request.user,
                serializer.validated_data['package_id'],
                serializer.validated_data.get('coupon_code')
            )
            return Response(WalletTransactionSerializer(tx).data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ApplyCouponView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=ApplyCouponSerializer)
    def post(self, request):
        serializer = ApplyCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            discount = WalletService.apply_coupon(
                serializer.validated_data['coupon_code'],
                serializer.validated_data['package_id']
            )
            return Response({'discount': discount})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class RefundView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=RefundSerializer)
    def post(self, request):
        serializer = RefundSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            tx = WalletService.refund_transaction(
                serializer.validated_data['transaction_id'],
                request.user
            )
            return Response(WalletTransactionSerializer(tx).data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ReferralBonusView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        # In real scenario, check if referral was completed; for MVP, just add bonus
        # Typically, this is triggered by the referred user completing signup
        # We'll provide a stub: add 5 credits as bonus
        try:
            tx = WalletService.credit_wallet(
                request.user,
                5,  # configurable
                'REFERRAL',
                description="Referral bonus",
                metadata={'referral_code': request.user.referral_code}
            )
            return Response(WalletTransactionSerializer(tx).data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)