import re
import json
from abc import ABC, abstractmethod
from typing import Dict, List, Tuple
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from openai import OpenAI
from anthropic import Anthropic
import google.generativeai as genai
from .models import Conversation, Message, ConversationAnalysis
from apps.ai.models import AIExpert
from apps.wallet.services import WalletService
from apps.safety.models import SafetyAssessment, CrisisResource
from apps.analytics.services import track_event
from core.exceptions import InsufficientCreditsError, SafetyBlockedError

# -----------------------------------------------------------------------------
# AI Provider Interface
# -----------------------------------------------------------------------------

class AIProviderInterface(ABC):
    @abstractmethod
    def generate_response(self, messages: List[Dict], system_prompt: str, **kwargs) -> Tuple[str, Dict]:
        """Return (response_text, metadata)"""
        pass


class OpenAIProvider(AIProviderInterface):
    def __init__(self, model="gpt-4o", temperature=0.7, max_tokens=1000):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        # Convert messages to OpenAI format
        openai_messages = [{"role": "system", "content": system_prompt}]
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            openai_messages.append({"role": role, "content": msg["content"]})

        response = self.client.chat.completions.create(
            model=self.model,
            messages=openai_messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs
        )
        text = response.choices[0].message.content
        metadata = {
            "model": self.model,
            "tokens": response.usage.total_tokens,
            "finish_reason": response.choices[0].finish_reason,
        }
        return text, metadata


class AnthropicProvider(AIProviderInterface):
    def __init__(self, model="claude-3-sonnet-20240229", temperature=0.7, max_tokens=1000):
        self.client = Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        # Anthropic expects a system prompt and a list of user/assistant messages
        anthropic_messages = []
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "assistant"
            anthropic_messages.append({"role": role, "content": msg["content"]})
        response = self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=anthropic_messages,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            **kwargs
        )
        text = response.content[0].text
        metadata = {
            "model": self.model,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "finish_reason": response.stop_reason,
        }
        return text, metadata


class GeminiProvider(AIProviderInterface):
    def __init__(self, model="gemini-1.5-pro", temperature=0.7, max_tokens=1000):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model = genai.GenerativeModel(model)
        self.temperature = temperature
        self.max_tokens = max_tokens

    def generate_response(self, messages, system_prompt, **kwargs):
        # Gemini uses a chat history
        chat = self.model.start_chat()
        # Send system prompt as first user message? Gemini doesn't have system prompt; we prepend it.
        full_prompt = f"{system_prompt}\n\n"
        for msg in messages:
            role = "user" if msg["sender"] == "user" else "model"
            full_prompt += f"{role}: {msg['content']}\n"
        response = chat.send_message(full_prompt, generation_config={"temperature": self.temperature, "max_output_tokens": self.max_tokens})
        text = response.text
        metadata = {
            "model": self.model,
            "tokens": response.usage_metadata.total_token_count,
            "finish_reason": "stop",  # approximate
        }
        return text, metadata


def get_ai_provider(ai_expert: AIExpert) -> AIProviderInterface:
    """Factory to get the appropriate AI provider based on expert config."""
    provider_map = {
        'openai': OpenAIProvider,
        'anthropic': AnthropicProvider,
        'gemini': GeminiProvider,
    }
    provider_class = provider_map.get(ai_expert.provider)
    if not provider_class:
        raise ValueError(f"Unsupported provider: {ai_expert.provider}")
    config = ai_expert.model_config or {}
    return provider_class(
        model=ai_expert.provider_model,
        temperature=config.get('temperature', 0.7),
        max_tokens=config.get('max_tokens', 1000),
    )

# -----------------------------------------------------------------------------
# Safety Layer
# -----------------------------------------------------------------------------

class SafetyService:
    # Configurable via settings or cache
    HIGH_RISK_KEYWORDS = [
        'suicide', 'kill myself', 'end my life', 'self harm', 'cut myself',
        'hurt myself', 'want to die', 'no reason to live'
    ]
    CRISIS_KEYWORDS = [
        'immediate help', 'emergency', 'crisis', 'attempting', 'overdose'
    ]

    @classmethod
    def check_safety(cls, message_text: str, user) -> Tuple[bool, str, str]:
        """Returns (blocked, risk_level, response_text)"""
        text_lower = message_text.lower()

        # Check crisis keywords first
        for kw in cls.CRISIS_KEYWORDS:
            if kw in text_lower:
                return True, 'crisis', cls._get_crisis_response(user)

        # Check high risk
        for kw in cls.HIGH_RISK_KEYWORDS:
            if kw in text_lower:
                return True, 'high_risk', cls._get_high_risk_response(user)

        # Optionally use AI classification for subtle risks (simplified)
        # Could call a lightweight model to assess sentiment
        return False, 'normal', None

    @classmethod
    def _get_crisis_response(cls, user):
        # Fetch crisis resources from db or config
        resources = CrisisResource.objects.filter(is_active=True)
        if resources.exists():
            res = resources.first()
            helpline = f"{res.helpline_name}: {res.helpline_number}"
        else:
            helpline = "Emergency helpline: 112 (India), 911 (US)"
        return (
            "I hear that you're going through a really difficult time. Your safety matters most. "
            "Please speak with a qualified professional who can support you. Here are resources that can help: "
            f"{helpline}. Would you like me to connect you with a professional?"
        )

    @classmethod
    def _get_high_risk_response(cls, user):
        return (
            "It sounds like you're feeling very overwhelmed right now. Please consider reaching out to a "
            "mental health professional or a trusted person. Remember, you are not alone. "
            "If you need immediate support, contact a helpline."
        )


# -----------------------------------------------------------------------------
# Conversation Service
# -----------------------------------------------------------------------------

class ConversationService:
    @staticmethod
    def start_conversation(user, ai_expert_slug, category_id=None, sub_category_id=None):
        """Create a new conversation; check free sessions and wallet."""
        # Get AI expert
        ai_expert = AIExpert.objects.get(slug=ai_expert_slug, is_active=True)
        # Check free sessions
        profile = user.profile
        free_limit = getattr(settings, 'FREE_SESSION_LIMIT', 4)
        free_remaining = free_limit - profile.free_sessions_used
        # If no free sessions, check wallet
        if free_remaining <= 0:
            wallet = WalletService.get_wallet(user)
            if wallet.balance < ai_expert.credit_cost_per_session:
                raise InsufficientCreditsError(
                    f"Need {ai_expert.credit_cost_per_session} credits, have {wallet.balance}"
                )
            free_session_used = False
        else:
            free_session_used = True

        # Create conversation
        with transaction.atomic():
            conv = Conversation.objects.create(
                user=user,
                ai_expert_type=ai_expert.slug,
                category_id=category_id,
                sub_category_id=sub_category_id,
                free_session_used=free_session_used,
                status='active',
            )
            if free_session_used:
                profile.free_sessions_used += 1
                profile.save(update_fields=['free_sessions_used'])
            # Track analytics
            track_event('FIRST_CHAT', user, conversation_id=conv.id, category=category_id)
        return conv

    @staticmethod
    def add_message(conversation_id, user, content):
        """Add a user message, run safety check, and trigger AI response async."""
        conv = Conversation.objects.get(id=conversation_id, user=user)
        if conv.status != 'active':
            raise ValueError("Conversation is not active")

        # Safety check
        blocked, risk_level, safety_response = SafetyService.check_safety(content, user)
        if blocked:
            # Log safety assessment
            SafetyAssessment.objects.create(
                user=user,
                conversation=conv,
                risk_level=risk_level.upper(),
                trigger_phrases=[kw for kw in SafetyService.HIGH_RISK_KEYWORDS if kw in content.lower()],
                detection_method='keyword',
                confidence_score=1.0,
                action_taken='blocked',
                escalation_status='auto_response'
            )
            # Return safety response as a system message
            system_msg = Message.objects.create(
                conversation=conv,
                sender='system',
                content=safety_response,
                metadata={'blocked': True, 'risk_level': risk_level}
            )
            conv.last_message_at = timezone.now()
            conv.message_count += 1
            conv.save(update_fields=['last_message_at', 'message_count'])
            return system_msg

        # Create user message
        user_msg = Message.objects.create(
            conversation=conv,
            sender='user',
            content=content,
        )
        conv.last_message_at = timezone.now()
        conv.message_count += 1
        conv.save(update_fields=['last_message_at', 'message_count'])

        # Trigger AI response asynchronously via Celery
        from .tasks import generate_ai_response_task
        generate_ai_response_task.delay(conv.id, user_msg.id)

        return user_msg

    @staticmethod
    def end_conversation(conversation_id, user):
        """Mark conversation as completed, charge credits if not free."""
        conv = Conversation.objects.get(id=conversation_id, user=user)
        if conv.status == 'completed':
            return
        # Determine if we should charge credits
        if not conv.free_session_used:
            ai_expert = AIExpert.objects.get(slug=conv.ai_expert_type)
            WalletService.debit_wallet(
                user,
                ai_expert.credit_cost_per_session,
                'AI_SESSION',
                conv.id,
                f"AI session with {ai_expert.name}"
            )
            conv.credits_charged = ai_expert.credit_cost_per_session
        conv.status = 'completed'
        conv.save(update_fields=['status', 'credits_charged'])
        track_event('AI_SESSION_COMPLETED', user, conversation_id=conv.id, messages=conv.message_count)
        return conv

    @staticmethod
    def analyze_conversation(conversation_id, user):
        """Run analysis (can be async) - simplified: use AI to extract structured data."""
        # For MVP, we could call a separate AI model to analyze conversation.
        # We'll implement a basic version that extracts from last messages.
        conv = Conversation.objects.get(id=conversation_id, user=user)
        messages = conv.messages.all().order_by('created_at')
        if messages.count() < 2:
            return None
        # Use a lightweight AI to get analysis (or use a rule-based approach)
        # Here we'll create a placeholder analysis
        analysis, created = ConversationAnalysis.objects.get_or_create(conversation=conv)
        # In real scenario, call AI to fill fields
        analysis.emotion = "discouraged"  # placeholder
        analysis.urgency = "medium"
        analysis.goal = "Career guidance"
        analysis.needs = ["emotional_support", "career_guidance"]
        analysis.recommended_actions = ["review_interview", "practice_mock"]
        analysis.safety_risk = "normal"
        analysis.save()
        return analysis

    @staticmethod
    def generate_comeback_plan(conversation_id, user):
        """Generate a comeback plan from conversation analysis."""
        conv = Conversation.objects.get(id=conversation_id, user=user)
        analysis = ConversationAnalysis.objects.get(conversation=conv)
        # Use AI to generate plan based on analysis
        # For MVP, we call a separate service (to be implemented in comeback app)
        from apps.comeback.services import ComebackPlanService
        return ComebackPlanService.generate_from_analysis(conv, analysis)