from django.db import transaction
from .models import ComebackPlan, ComebackTask
from apps.conversations.models import ConversationAnalysis
from apps.analytics.services import track_event


class ComebackPlanService:
    @staticmethod
    def generate_from_analysis(conversation, analysis: ConversationAnalysis):
        """
        Generate a comeback plan based on conversation analysis.
        Idempotent: returns (plan, created=False) if a plan already exists
        for this conversation.

        In production, `analysis` would feed an AI prompt to produce tasks.
        For MVP we create a static template.
        """
        created = False

        with transaction.atomic():
            existing = ComebackPlan.objects.filter(
                conversation=conversation,
                user=conversation.user,
            ).first()
            if existing:
                return existing, False

            plan = ComebackPlan.objects.create(
                user=conversation.user,
                conversation=conversation,
                title=f"Comeback Plan - {conversation.ai_expert_type}",
                description="Personalized plan based on your conversation.",
                category=conversation.category,
                status='active',
                data={'today': [], 'this_week': [], 'longer_term': []},
            )

            tasks = [
                {'title': 'Reflect on your goals', 'section': 'today', 'priority': 10},
                {'title': 'Write down your challenges', 'section': 'today', 'priority': 8},
                {'title': 'Explore career options', 'section': 'this_week', 'priority': 7},
                {'title': 'Connect with a mentor', 'section': 'this_week', 'priority': 6},
                {'title': 'Develop a skill improvement plan', 'section': 'longer_term', 'priority': 5},
            ]
            ComebackTask.objects.bulk_create([
                ComebackTask(
                    plan=plan,
                    title=t['title'],
                    section=t['section'],
                    priority=t['priority'],
                    status='TODO',
                ) for t in tasks
            ])

            plan.data = {
                'today': list(plan.tasks.filter(section='today').values_list('title', flat=True)),
                'this_week': list(plan.tasks.filter(section='this_week').values_list('title', flat=True)),
                'longer_term': list(plan.tasks.filter(section='longer_term').values_list('title', flat=True)),
            }
            plan.save(update_fields=['data', 'updated_at'])
            created = True

        # Analytics outside the transaction; ignore failures
        if created:
            try:
                track_event(
                    'COMEBACK_PLAN_CREATED',
                    conversation.user,
                    plan_id=plan.id,
                    category=plan.category_id,
                )
            except Exception:
                pass

        return plan, created

    @staticmethod
    def get_progress(user):
        """Get progress stats for user's active plans."""
        plans = ComebackPlan.objects.filter(user=user, status='active')
        total_tasks = ComebackTask.objects.filter(plan__in=plans).count()
        completed_tasks = ComebackTask.objects.filter(
            plan__in=plans, status='COMPLETED'
        ).count()
        progress = (
            round(completed_tasks / total_tasks * 100, 2) if total_tasks else 0.0
        )
        return {
            'total_plans': plans.count(),
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'progress_percentage': progress,
        }