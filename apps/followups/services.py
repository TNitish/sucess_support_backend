from django.utils import timezone
from django.db import transaction
from django.template import Template, Context
from .models import FollowUp, FollowUpTemplate
from apps.notifications.services import NotificationService
from apps.analytics.services import track_followup_completed

class FollowUpService:
    @staticmethod
    def schedule_followup(user, follow_up_type, scheduled_for, title, message_template,
                          conversation=None, expert_session=None, response_needed=False):
        """Schedule a new follow-up."""
        followup = FollowUp.objects.create(
            user=user,
            conversation=conversation,
            expert_session=expert_session,
            title=title,
            message_template=message_template,
            scheduled_for=scheduled_for,
            follow_up_type=follow_up_type,
            response_needed=response_needed,
            status='SCHEDULED'
        )
        return followup

    @staticmethod
    def render_message(followup, user):
        """Render the message template with user context."""
        context = {
            'user': user,
            'full_name': user.profile.full_name if hasattr(user, 'profile') else user.email,
            'followup': followup,
        }
        template = Template(followup.message_template)
        return template.render(Context(context))

    @staticmethod
    def deliver_followup(followup_id):
        """Deliver a follow-up (called by Celery)."""
        try:
            followup = FollowUp.objects.get(id=followup_id, status='SCHEDULED')
        except FollowUp.DoesNotExist:
            return

        # Render message
        rendered = FollowUpService.render_message(followup, followup.user)
        followup.message_rendered = rendered
        followup.delivered_at = timezone.now()
        followup.status = 'DELIVERED'
        followup.save(update_fields=['message_rendered', 'delivered_at', 'status'])

        # Send notification
        NotificationService.send_notification(
            user=followup.user,
            notification_type='FOLLOW_UP',
            title=followup.title,
            body=rendered,
            data={'followup_id': str(followup.id)}
        )

        # Track event
        track_followup_completed(followup.user, followup.id, followup.follow_up_type)

    @staticmethod
    def respond_to_followup(followup_id, user, response_text):
        """Record user response to a follow-up."""
        followup = FollowUp.objects.get(id=followup_id, user=user)
        if followup.status != 'DELIVERED':
            raise ValueError("Follow-up not delivered")
        followup.user_response = response_text
        followup.responded_at = timezone.now()
        followup.status = 'RESPONDED'
        followup.save(update_fields=['user_response', 'responded_at', 'status'])
        return followup

    @staticmethod
    def skip_followup(followup_id, user):
        """Skip a follow-up."""
        followup = FollowUp.objects.get(id=followup_id, user=user)
        followup.status = 'SKIPPED'
        followup.save(update_fields=['status'])
        return followup

    @staticmethod
    def cancel_followup(followup_id, user):
        """Cancel a scheduled follow-up."""
        followup = FollowUp.objects.get(id=followup_id, user=user)
        if followup.status != 'SCHEDULED':
            raise ValueError("Only scheduled follow-ups can be cancelled")
        followup.status = 'CANCELLED'
        followup.save(update_fields=['status'])
        return followup

    @staticmethod
    def get_templates():
        """Get active follow-up templates."""
        return FollowUpTemplate.objects.filter(is_active=True)

    @staticmethod
    def create_from_template(user, template_slug, scheduled_for, context_data=None):
        """Create a follow-up from a template."""
        template = FollowUpTemplate.objects.get(slug=template_slug, is_active=True)
        # Build message with context
        context = Context(context_data or {})
        rendered_template = Template(template.message_template).render(context)
        followup = FollowUpService.schedule_followup(
            user=user,
            follow_up_type=template.follow_up_type,
            scheduled_for=scheduled_for,
            title=template.name,
            message_template=template.message_template,
            response_needed=False  # default
        )
        # We don't render yet; will be rendered at delivery time.
        return followup