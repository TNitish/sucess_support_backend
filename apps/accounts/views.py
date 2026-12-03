from rest_framework import generics, status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.settings import api_settings
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from django.conf import settings
from drf_spectacular.utils import extend_schema

from .models import User, UserProfile, Device
from .serializers import (
    RegisterSerializer, LoginSerializer, OTPRequestSerializer,
    OTPVerifySerializer, ProfileSerializer, PasswordResetRequestSerializer,
    PasswordResetConfirmSerializer, DeviceRegistrationSerializer
)
from .services import OTPService, ReferralService
from .throttling import FlexibleScopedRateThrottle  # custom throttle
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail

try:
    from rest_framework_simplejwt.token_blacklist.models import (
        OutstandingToken,
        BlacklistedToken,
    )
except ImportError:
    OutstandingToken = BlacklistedToken = None

User = get_user_model()


class IsVerified(permissions.BasePermission):
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_verified
        )


def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        return x_forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    refresh['token_version'] = user.token_version
    return refresh


def blacklist_user_tokens(user):
    """Best-effort blacklist of all outstanding refresh tokens for a user."""
    if OutstandingToken is None or BlacklistedToken is None:
        return
    try:
        for token in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=token)
    except Exception:
        pass


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = (permissions.AllowAny,)

    @extend_schema(summary="Register a new user")
    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({
            'message': 'User registered. Please verify your account.',
            'user': {
                'id': user.id,
                'email': user.email,
                'is_verified': user.is_verified,
            }
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [FlexibleScopedRateThrottle]
    throttle_scope = 'login'

    @extend_schema(request=LoginSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']

        if not user.is_verified:
            return Response(
                {'error': 'Account is not verified. Please verify via OTP.'},
                status=status.HTTP_403_FORBIDDEN
            )

        refresh = get_tokens_for_user(user)
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': user.id,
                'email': user.email,
                'is_verified': user.is_verified,
            }
        })


class OTPRequestView(APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [FlexibleScopedRateThrottle]
    throttle_scope = 'otp'

    @extend_schema(request=OTPRequestSerializer)
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data['identifier']
        channel = serializer.validated_data['channel']

        ip = get_client_ip(request)
        identifier_key = f'otp_request_id_{identifier}'
        ip_key = f'otp_request_ip_{ip}'

        id_attempts = cache.get(identifier_key, 0)
        ip_attempts = cache.get(ip_key, 0)

        if id_attempts >= 5 or ip_attempts >= 20:
            return Response(
                {'error': 'Too many OTP requests. Try later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        cache.set(identifier_key, id_attempts + 1, timeout=900)
        cache.set(ip_key, ip_attempts + 1, timeout=900)

        OTPService.send_otp(identifier, channel)
        return Response({'message': f'OTP sent to {identifier}'})


class OTPVerifyView(APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [FlexibleScopedRateThrottle]
    throttle_scope = 'otp_verify'

    @extend_schema(request=OTPVerifySerializer)
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data['identifier']
        otp = serializer.validated_data['otp']

        attempt_key = f'otp_verify_attempts_{identifier}'
        attempts = cache.get(attempt_key, 0)
        if attempts >= 5:
            return Response(
                {'error': 'Too many verification attempts. Try later.'},
                status=status.HTTP_429_TOO_MANY_REQUESTS
            )

        if OTPService.verify_otp(identifier, otp):
            user = User.objects.filter(email__iexact=identifier).first()
            if not user:
                user = User.objects.filter(phone_number=identifier).first()

            if not user:
                cache.set(attempt_key, attempts + 1, timeout=900)
                return Response(
                    {'error': 'Invalid OTP'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not user.is_active:
                cache.set(attempt_key, attempts + 1, timeout=900)
                return Response(
                    {'error': 'Invalid OTP'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            user.is_verified = True
            user.save(update_fields=['is_verified'])

            cache.delete(attempt_key)

            refresh = get_tokens_for_user(user)
            return Response({
                'message': 'Verification successful',
                'access': str(refresh.access_token),
                'refresh': str(refresh),
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'is_verified': user.is_verified,
                }
            })

        cache.set(attempt_key, attempts + 1, timeout=900)
        return Response(
            {'error': 'Invalid OTP'},
            status=status.HTTP_400_BAD_REQUEST
        )


class RefreshTokenView(APIView):
    permission_classes = (permissions.AllowAny,)

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response(
                {'error': 'Refresh token required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            old_refresh = RefreshToken(refresh_token)

            if api_settings.BLACKLIST_AFTER_ROTATION:
                try:
                    old_refresh.blacklist()
                except AttributeError:
                    pass  # blacklist app not installed

            user_id = old_refresh.payload.get('user_id')
            token_version = old_refresh.payload.get('token_version')

            if not user_id:
                return Response(
                    {'error': 'Invalid refresh token'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                user = User.objects.get(id=user_id)
            except (User.DoesNotExist, DjangoValidationError, ValueError):
                return Response(
                    {'error': 'Invalid refresh token'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not user.is_active:
                return Response(
                    {'error': 'Account is disabled'},
                    status=status.HTTP_403_FORBIDDEN
                )

            if not user.is_verified:
                return Response(
                    {'error': 'Account is not verified'},
                    status=status.HTTP_403_FORBIDDEN
                )

            if token_version is not None and token_version != user.token_version:
                return Response(
                    {'error': 'Invalid refresh token'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

            new_refresh = get_tokens_for_user(user)

            return Response({
                'access': str(new_refresh.access_token),
                'refresh': str(new_refresh),
            })
        except TokenError:
            return Response(
                {'error': 'Invalid refresh token'},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception:
            return Response(
                {'error': 'Invalid refresh token'},
                status=status.HTTP_400_BAD_REQUEST
            )


class LogoutView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except AttributeError:
                pass  # blacklist app not installed
            except Exception:
                pass  # invalid token, but logout should still succeed
        return Response({'message': 'Logged out successfully'})


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = (permissions.IsAuthenticated, IsVerified)

    def get_object(self):
        profile, created = UserProfile.objects.get_or_create(user=self.request.user)
        return profile


class DeleteAccountView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVerified)

    def post(self, request):
        user = request.user
        user.is_active = False
        user.email = f'deleted_{user.id}@example.com'
        user.phone_number = None
        user.token_version += 1
        user.save(update_fields=[
            'is_active', 'email', 'phone_number', 'token_version'
        ])
        blacklist_user_tokens(user)
        return Response({'message': 'Account deactivated successfully'})


class ReferralInfoView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVerified)

    def get(self, request):
        info = ReferralService.get_referral_info(request.user)
        return Response(info)


class DeviceRegistrationView(APIView):
    permission_classes = (permissions.IsAuthenticated, IsVerified)

    def post(self, request):
        serializer = DeviceRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device, created = Device.objects.update_or_create(
            user=request.user,
            device_id=serializer.validated_data['device_id'],
            defaults={
                'push_token': serializer.validated_data.get('push_token'),
                'platform': serializer.validated_data['platform'],
                'is_active': True,
            }
        )
        return Response(
            {'message': 'Device registered'},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class PasswordResetRequestView(APIView):
    permission_classes = (permissions.AllowAny,)
    throttle_classes = [FlexibleScopedRateThrottle]
    throttle_scope = 'password_reset'

    @extend_schema(request=PasswordResetRequestSerializer)
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data['email']

        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)

            frontend_url = getattr(settings, 'FRONTEND_URL', '')
            reset_link = f"{frontend_url}/reset-password?uid={uid}&token={token}"

            send_mail(
                subject="Password reset request",
                message=f"Use this link to reset your password: {reset_link}",
                from_email=getattr(
                    settings,
                    'DEFAULT_FROM_EMAIL',
                    'noreply@example.com'
                ),
                recipient_list=[user.email],
                fail_silently=True,
            )

        return Response({
            "message": "If that email exists, a password reset link has been sent."
        })


class PasswordResetConfirmView(APIView):
    permission_classes = (permissions.AllowAny,)

    @extend_schema(request=PasswordResetConfirmSerializer)
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uidb64 = serializer.validated_data['uid']
        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']

        # ------------------------------------------------------------------
        # Decode uid safely
        # ------------------------------------------------------------------
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
        except (TypeError, ValueError, OverflowError):
            return Response(
                {"error": "Invalid reset link"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ------------------------------------------------------------------
        # Fetch user — catch ValidationError for malformed UUIDs like "1"
        # ------------------------------------------------------------------
        try:
            user = User.objects.get(pk=uid)
        except (
            TypeError,
            ValueError,
            OverflowError,
            User.DoesNotExist,
            DjangoValidationError,   # <-- catches "1 is not a valid UUID"
        ):
            return Response(
                {"error": "Invalid reset link"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {"error": "Invalid or expired token"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.set_password(new_password)
        user.token_version += 1
        user.save(update_fields=['password', 'token_version'])
        blacklist_user_tokens(user)

        return Response(
            {"message": "Password has been reset successfully."}
        )