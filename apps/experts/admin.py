from django.contrib import admin
from .models import Expert, ExpertAvailability, ExpertSession, ExpertReview, ExpertCategory

@admin.register(Expert)
class ExpertAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'user', 'verification_status', 'is_available', 'rating', 'total_sessions')
    list_filter = ('verification_status', 'is_available', 'status')
    search_fields = ('full_name', 'user__email', 'expertise')
    readonly_fields = ('rating', 'total_reviews', 'total_sessions')

@admin.register(ExpertAvailability)
class ExpertAvailabilityAdmin(admin.ModelAdmin):
    list_display = ('expert', 'day_of_week', 'start_time', 'end_time', 'is_available')
    list_filter = ('is_available', 'is_recurring')

@admin.register(ExpertSession)
class ExpertSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'expert', 'status', 'scheduled_start', 'credits_charged')
    list_filter = ('status', 'matched_by')
    search_fields = ('user__email', 'expert__full_name')

@admin.register(ExpertReview)
class ExpertReviewAdmin(admin.ModelAdmin):
    list_display = ('expert', 'user', 'rating', 'moderation_status', 'created_at')
    list_filter = ('moderation_status', 'is_public')
    search_fields = ('user__email', 'expert__full_name', 'comment')