from celery import shared_task
from django.utils import timezone
from .models import Conversation, Message, AIExpert
from .services import get_ai_provider, ConversationService
from apps.safety.models import SafetyAssessment
import logging

logger = logging.getLogger(__name__)

@shared_task
def generate_ai_response_task(conversation_id, user_message_id):
    try:
        conv = Conversation.objects.get(id=conversation_id)
        if conv.status != 'active':
            return

        # Get the AI expert
        ai_expert = AIExpert.objects.get(slug=conv.ai_expert_type, is_active=True)
        provider = get_ai_provider(ai_expert)

        # Get conversation history (last 10 messages)
        messages_qs = conv.messages.all().order_by('created_at')
        history = list(messages_qs.values('sender', 'content'))

        # Generate response
        response_text, metadata = provider.generate_response(
            messages=history,
            system_prompt=ai_expert.system_prompt
        )

        # Create AI message
        ai_msg = Message.objects.create(
            conversation=conv,
            sender='ai',
            content=response_text,
            metadata=metadata
        )
        conv.last_message_at = timezone.now()
        conv.message_count += 1
        conv.save(update_fields=['last_message_at', 'message_count'])

        # Optionally run analysis after message if conversation is long enough
        if conv.message_count >= 3:
            ConversationService.analyze_conversation(conv.id, conv.user)

    except Exception as e:
        logger.error(f"AI response task failed: {e}")