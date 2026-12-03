from django.db.models import Q, Count, Avg, F
from django.utils import timezone
from datetime import timedelta
from .models import Expert, ExpertAvailability, ExpertCategory
from apps.conversations.models import Category, SubCategory

class MatchingEngine:
    @staticmethod
    def match_experts(user, category_slug=None, sub_category_slug=None, problem_text=None, limit=5):
        """
        Return top experts based on category, subcategory, availability, rating.
        """
        queryset = Expert.objects.filter(status='active', is_available=True, verification_status='verified')

        category = None
        sub_category = None
        if category_slug:
            try:
                category = Category.objects.get(slug=category_slug)
                queryset = queryset.filter(categories=category)
            except Category.DoesNotExist:
                pass

        if sub_category_slug:
            try:
                sub_category = SubCategory.objects.get(slug=sub_category_slug)
            except SubCategory.DoesNotExist:
                pass

        # Availability: include recurring and one-off availability in next 7 days
        now = timezone.now()
        week_later = now + timedelta(days=7)
        available_expert_ids = ExpertAvailability.objects.filter(
            is_available=True
        ).filter(
            Q(is_recurring=True) | Q(date__gte=now.date(), date__lte=week_later.date())
        ).values_list('expert_id', flat=True).distinct()
        queryset = queryset.filter(id__in=available_expert_ids)

        experts = list(queryset.annotate(
            avg_rating=F('rating'),
            total_sessions=F('total_sessions'),
        ))

        for expert in experts:
            score = 0
            if category:
                cat_match = expert.categories.filter(id=category.id).exists()
                if cat_match:
                    score += 35
                    if sub_category:
                        if ExpertCategory.objects.filter(expert=expert, sub_category=sub_category).exists():
                            score += 20
            score += 20  # availability
            if expert.rating >= 4.0:
                score += 10
            elif expert.rating >= 3.0:
                score += 5

            if problem_text:
                keywords = problem_text.lower().split()
                expertise_lower = expert.expertise.lower()
                bio_lower = expert.bio.lower()
                for kw in keywords:
                    if kw in expertise_lower or kw in bio_lower:
                        score += 2

            expert._match_score = score

        experts.sort(key=lambda x: x._match_score, reverse=True)
        return experts[:limit]