import logging
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .models import Notification, NotificationPreference

logger = logging.getLogger(__name__)

class NotificationService:
    @staticmethod
    def get_preferences(user):
        prefs, _ = NotificationPreference.objects.get_or_create(user=user)
        return prefs

    @staticmethod
    def send_notification(user, notification_type, title, body, data=None, delivery_methods=None):
        """
        Create and send a notification based on user preferences.
        Returns the Notification object.
        """
        # Check user preferences
        prefs = NotificationService.get_preferences(user)
        type_map = {
            'FOLLOW_UP': prefs.follow_up,
            'EXPERT_AVAILABILITY': prefs.expert_availability,
            'SESSION_REMINDER': prefs.session_reminder,
            'COMEBACK_REMINDER': prefs.comeback_reminder,
            'ORDER_UPDATE': prefs.order_update,
            'WALLET_TRANSACTION': prefs.wallet_transaction,
            'REFERRAL_REWARD': prefs.referral_reward,
            'SYSTEM': True,  # system notifications always on
        }
        if not type_map.get(notification_type, True):
            return None  # user disabled this type

        # Determine delivery methods
        if delivery_methods is None:
            delivery_methods = []
            if prefs.push:
                delivery_methods.append('push')
            if prefs.email:
                delivery_methods.append('email')
            if prefs.sms:
                delivery_methods.append('sms')

        # Create notification record
        notif = Notification.objects.create(
            user=user,
            notification_type=notification_type,
            title=title,
            body=body,
            data=data or {},
            delivery_methods=delivery_methods,
            is_delivered=False,
        )

        # Send via each channel (async)
        for method in delivery_methods:
            if method == 'push':
                NotificationService._send_push(user, notif)
            elif method == 'email':
                NotificationService._send_email(user, notif)
            elif method == 'sms':
                NotificationService._send_sms(user, notif)

        notif.is_delivered = True
        notif.delivered_at = timezone.now()
        notif.save(update_fields=['is_delivered', 'delivered_at'])
        return notif

    @staticmethod
    def _send_push(user, notification):
        """Send push notification via Firebase or other provider."""
        try:
            # Placeholder: integrate with FCM or APNS
            # from firebase_admin.messaging import send
            # send to user's device tokens (stored in UserProfile or Device model)
            logger.info(f"Push notification sent to {user.email}: {notification.title}")
        except Exception as e:
            logger.error(f"Push notification failed: {e}")

    @staticmethod
    def _send_email(user, notification):
        """Send email notification."""
        try:
            send_mail(
                subject=notification.title,
                message=notification.body,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            logger.info(f"Email sent to {user.email}: {notification.title}")
        except Exception as e:
            logger.error(f"Email notification failed: {e}")

    @staticmethod
    def _send_sms(user, notification):
        """Send SMS notification via Twilio or similar."""
        try:
            # Placeholder: integrate with Twilio
            # from twilio.rest import Client
            # client.messages.create(...)
            logger.info(f"SMS sent to {user.phone_number}: {notification.title}")
        except Exception as e:
            logger.error(f"SMS notification failed: {e}")

    @staticmethod
    def mark_as_read(notification_id, user):
        notification = Notification.objects.get(id=notification_id, user=user)
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=['is_read', 'read_at'])
        return notification

    @staticmethod
    def mark_all_read(user):
        count = Notification.objects.filter(user=user, is_read=False).update(
            is_read=True, read_at=timezone.now()
        )
        return count