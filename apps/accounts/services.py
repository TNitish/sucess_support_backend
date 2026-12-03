import logging
import random
import string

from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


class OTPService:
    OTP_CACHE_PREFIX = "otp_"
    OTP_LENGTH = 6
    OTP_EXPIRY_MINUTES = 10

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @classmethod
    def _cache_key(cls, identifier: str) -> str:
        return f"{cls.OTP_CACHE_PREFIX}{identifier.lower()}"

    @classmethod
    def _attempts_key(cls, identifier: str) -> str:
        return f"{cls.OTP_CACHE_PREFIX}attempts_{identifier.lower()}"

    # ------------------------------------------------------------------
    # Generate + send
    # ------------------------------------------------------------------
    @classmethod
    def generate_otp(cls) -> str:
        return "".join(random.choices(string.digits, k=cls.OTP_LENGTH))

    @classmethod
    def send_otp(cls, identifier: str, channel: str = "email") -> bool:
        otp = cls.generate_otp()
        cache_key = cls._cache_key(identifier)

        # Store OTP with expiry
        cache.set(cache_key, otp, timeout=cls.OTP_EXPIRY_MINUTES * 60)
        # Reset attempt counter whenever a new OTP is issued
        cache.delete(cls._attempts_key(identifier))

        # ------------------------------------------------------------------
        # DEV: Log the OTP so we can read it from the runserver terminal
        # ------------------------------------------------------------------
        print("\n" + "=" * 60)
        print(f"[DEV OTP] {channel.upper()} -> {identifier}: {otp}")
        print("=" * 60 + "\n")
        logger.warning(
            "OTP generated for %s (%s): %s", identifier, channel, otp
        )

        # ------------------------------------------------------------------
        # Email channel
        # ------------------------------------------------------------------
        if channel == "email":
            subject = "Your COMATO OTP"
            message = (
                f"Your OTP is {otp}. "
                f"It will expire in {cls.OTP_EXPIRY_MINUTES} minutes."
            )
            try:
                send_mail(
                    subject,
                    message,
                    getattr(
                        settings,
                        "DEFAULT_FROM_EMAIL",
                        "noreply@example.com",
                    ),
                    [identifier],
                    fail_silently=True,   # don't crash if SMTP fails
                )
            except Exception as exc:
                # In dev this is expected — the console backend just prints.
                logger.exception("Failed to send OTP email: %s", exc)

        # ------------------------------------------------------------------
        # SMS channel (placeholder — integrate Twilio later)
        # ------------------------------------------------------------------
        elif channel == "sms":
            logger.info("SMS OTP would be sent to %s", identifier)

        return True

    # ------------------------------------------------------------------
    # Verify
    # ------------------------------------------------------------------
    @classmethod
    def verify_otp(cls, identifier: str, otp: str) -> bool:
        cache_key = cls._cache_key(identifier)
        attempts_key = cls._attempts_key(identifier)

        stored_otp = cache.get(cache_key)
        if stored_otp is None:
            logger.info("OTP verify failed: no OTP stored for %s", identifier)
            return False

        if str(stored_otp) != str(otp):
            attempts = cache.get(attempts_key, 0) + 1
            cache.set(
                attempts_key,
                attempts,
                timeout=cls.OTP_EXPIRY_MINUTES * 60,
            )
            logger.warning(
                "OTP verify failed for %s (attempt %s)", identifier, attempts
            )
            return False

        # Success — consume the OTP
        cache.delete(cache_key)
        cache.delete(attempts_key)
        logger.info("OTP verified successfully for %s", identifier)
        return True


class ReferralService:
    @staticmethod
    def get_referral_info(user):
        web_app_url = getattr(settings, "WEB_APP_URL", "http://localhost:3000")
        return {
            "referral_code": user.referral_code,
            "referral_url": f"{web_app_url}/?ref={user.referral_code}",
            "rewards": {
                "referrer_bonus": 10,   # credits
                "referee_bonus": 5,
            },
        }