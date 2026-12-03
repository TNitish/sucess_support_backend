from django.contrib import admin
from .models import FollowUp, FollowUpTemplate

@admin.register(FollowUpTemplate)
class FollowUpTemplateAdmin(admin.ModelAdmin):
    list_display = ('name', 'follow_up_type', 'is_active')
    list_filter = ('is_active', 'follow_up_type')
    search_fields = ('name',)

@admin.register(FollowUp)
class FollowUpAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'title', 'status', 'scheduled_for', 'delivered_at')
    list_filter = ('status', 'follow_up_type')
    search_fields = ('user__email', 'title')
    readonly_fields = ('id', 'created_at', 'updated_at')