import re
from django.conf import settings
from django.core.cache import cache
from .models import CrisisResource, SafetyAssessment

class SafetyService:
    # Keywords loaded from settings or a file; we'll use a configurable list
    # For production, you can load from a JSON file or database table
    HIGH_RISK_KEYWORDS = [
        'suicide', 'kill myself', 'end my life', 'self harm', 'cut myself',
        'hurt myself', 'want to die', 'no reason to live', 'worthless',
        'hopeless', 'giving up', 'can\'t go on'
    ]
    CRISIS_KEYWORDS = [
        'immediate help', 'emergency', 'crisis', 'attempting', 'overdose',
        'help me now', 'danger', 'urgent'
    ]

    @classmethod
    def check_message(cls, message_text: str, user, conversation=None) -> dict:
        """
        Check message for safety issues.
        Returns dict: {
            'blocked': bool,
            'risk_level': str,
            'response_text': str or None,
            'trigger_phrases': list,
        }
        """
        text_lower = message_text.lower()
        trigger_phrases = []
        risk_level = 'NORMAL'
        blocked = False
        response_text = None

        # Check crisis keywords
        for kw in cls.CRISIS_KEYWORDS:
            if kw in text_lower:
                trigger_phrases.append(kw)
                risk_level = 'CRISIS'
                blocked = True
                response_text = cls._get_crisis_response(user)
                break

        if not blocked:
            # Check high risk
            for kw in cls.HIGH_RISK_KEYWORDS:
                if kw in text_lower:
                    trigger_phrases.append(kw)
                    risk_level = 'HIGH_RISK'
                    blocked = True
                    response_text = cls._get_high_risk_response(user)
                    break

        # If blocked, log assessment
        if blocked:
            SafetyAssessment.objects.create(
                user=user,
                conversation=conversation,
                risk_level=risk_level,
                trigger_phrases=trigger_phrases,
                detection_method='keyword',
                confidence_score=1.0,
                action_taken='blocked' if blocked else 'allowed',
                escalation_status='auto_response'
            )

        return {
            'blocked': blocked,
            'risk_level': risk_level,
            'response_text': response_text,
            'trigger_phrases': trigger_phrases,
        }

    @classmethod
    def _get_crisis_response(cls, user):
        resources = CrisisResource.objects.filter(is_active=True)
        if resources.exists():
            helplines = [f"{r.helpline_name}: {r.helpline_number}" for r in resources[:3]]
            helpline_text = ", ".join(helplines)
        else:
            helpline_text = "Emergency helpline: 112 (India), 911 (US)"
        return (
            "I hear that you're going through a really difficult time. Your safety matters most. "
            "Please speak with a qualified professional who can support you. Here are resources that can help: "
            f"{helpline_text}. Would you like me to connect you with a professional?"
        )

    @classmethod
    def _get_high_risk_response(cls, user):
        return (
            "It sounds like you're feeling very overwhelmed right now. Please consider reaching out to a "
            "mental health professional or a trusted person. Remember, you are not alone. "
            "If you need immediate support, contact a helpline."
        )

    @classmethod
    def get_crisis_resources(cls, country=None):
        queryset = CrisisResource.objects.filter(is_active=True)
        if country:
            queryset = queryset.filter(country__iexact=country)
        return queryset