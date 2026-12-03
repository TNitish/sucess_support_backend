import json
from django.utils import timezone
from .models import AnalyticsEvent

def track_event(event_type, user=None, session_id=None, data=None, request=None):
    """Track an analytics event."""
    event = AnalyticsEvent(
        event_type=event_type,
        user=user,
        session_id=session_id,
        data=data or {},
    )
    if request:
        event.ip_address = request.META.get('REMOTE_ADDR')
        event.user_agent = request.META.get('HTTP_USER_AGENT', '')
    event.save()
    return event

# Helper functions for common events
def track_user_registered(user, method='email', request=None):
    track_event('USER_REGISTERED', user=user, data={'method': method}, request=request)

def track_first_chat(user, conversation_id, category=None, request=None):
    track_event('FIRST_CHAT', user=user, data={'conversation_id': str(conversation_id), 'category': category}, request=request)

def track_free_chat_used(user, conversation_id, remaining, request=None):
    track_event('FREE_CHAT_USED', user=user, data={'conversation_id': str(conversation_id), 'remaining': remaining}, request=request)

def track_ai_session_completed(user, conversation_id, messages, duration=None, request=None):
    track_event('AI_SESSION_COMPLETED', user=user, data={'conversation_id': str(conversation_id), 'messages': messages, 'duration': duration}, request=request)

def track_comeback_plan_created(user, plan_id, category=None, request=None):
    track_event('COMEBACK_PLAN_CREATED', user=user, data={'plan_id': str(plan_id), 'category': category}, request=request)

def track_task_completed(user, task_id, plan_id, request=None):
    track_event('TASK_COMPLETED', user=user, data={'task_id': str(task_id), 'plan_id': str(plan_id)}, request=request)

def track_followup_completed(user, followup_id, type, request=None):
    track_event('FOLLOWUP_COMPLETED', user=user, data={'followup_id': str(followup_id), 'type': type}, request=request)

def track_expert_viewed(user, expert_id, request=None):
    track_event('EXPERT_VIEWED', user=user, data={'expert_id': str(expert_id)}, request=request)

def track_expert_session_booked(user, session_id, expert_id, credits, request=None):
    track_event('EXPERT_SESSION_BOOKED', user=user, data={'session_id': str(session_id), 'expert_id': str(expert_id), 'credits': credits}, request=request)

def track_credits_purchased(user, amount, package_id, price, request=None):
    track_event('CREDITS_PURCHASED', user=user, data={'amount': amount, 'package_id': str(package_id), 'price': str(price)}, request=request)

def track_credits_spent(user, amount, type, reference_id, request=None):
    track_event('CREDITS_SPENT', user=user, data={'amount': amount, 'type': type, 'reference_id': str(reference_id)}, request=request)

def track_product_viewed(user, product_id, request=None):
    track_event('PRODUCT_VIEWED', user=user, data={'product_id': str(product_id)}, request=request)

def track_product_purchased(user, order_id, product_id, price, request=None):
    track_event('PRODUCT_PURCHASED', user=user, data={'order_id': str(order_id), 'product_id': str(product_id), 'price': str(price)}, request=request)

def track_referral_completed(referrer, referred, reward, request=None):
    track_event('REFERRAL_COMPLETED', user=referrer, data={'referred_id': str(referred.id), 'reward': reward}, request=request)