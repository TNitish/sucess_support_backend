from typing import Dict, List, Optional
from .models import AIExpert
from .factory import get_ai_provider
from apps.safety.services import SafetyService
from apps.wallet.services import WalletService
from apps.analytics.services import track_ai_session_completed
from core.exceptions import InsufficientCreditsError, SafetyBlockedError

class AIService:
    @staticmethod
    def generate_response(conversation, user_message):
        """Generate AI response, including safety check and credit validation."""
        # Safety check
        safety_result = SafetyService.check_message(user_message, user, conversation)
        if safety_result['blocked']:
            raise SafetyBlockedError(safety_result['response_text'])

        # Get AI expert
        ai_expert = AIExpert.objects.get(slug=conversation.ai_expert_type, is_active=True)

        # Check credits (if not free)
        if not conversation.free_session_used:
            wallet = WalletService.get_wallet(user)
            if wallet.balance < ai_expert.credit_cost_per_session:
                raise InsufficientCreditsError(
                    f"Need {ai_expert.credit_cost_per_session} credits, have {wallet.balance}"
                )

        # Get conversation history
        history = list(conversation.messages.all().values('sender', 'content'))

        # Generate response
        provider = get_ai_provider(ai_expert)
        response_text, metadata = provider.generate_response(
            messages=history,
            system_prompt=ai_expert.system_prompt
        )

        # Deduct credits if not free
        if not conversation.free_session_used:
            WalletService.debit_wallet(
                user,
                ai_expert.credit_cost_per_session,
                'AI_SESSION',
                conversation.id,
                f"AI session with {ai_expert.name}"
            )
            conversation.credits_charged = ai_expert.credit_cost_per_session
            conversation.save(update_fields=['credits_charged'])

        # Track analytics
        track_ai_session_completed(user, conversation.id, len(history))

        return response_text, metadata

    @staticmethod
    def analyze_conversation(conversation):
        """Run AI analysis on conversation to extract structured data."""
        # For MVP, we can call a lightweight AI model to analyze.
        # We'll use a simple rule‑based placeholder; in production, call an AI.
        # This could be extended to use a separate analysis provider.
        from conversations.models import ConversationAnalysis
        analysis, _ = ConversationAnalysis.objects.get_or_create(conversation=conversation)
        # Example: use keywords to determine emotion, urgency, etc.
        messages = conversation.messages.all()
        text = " ".join([m.content for m in messages if m.sender == 'user'])
        # Simple heuristic (replace with AI call)
        if any(word in text.lower() for word in ['sad', 'depressed', 'anxious']):
            analysis.emotion = 'anxious'
        else:
            analysis.emotion = 'neutral'
        analysis.save()
        return analysis