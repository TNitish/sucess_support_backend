from django.contrib import admin
from .models import ComebackPlan, ComebackTask

@admin.register(ComebackPlan)
class ComebackPlanAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'status', 'started_at', 'completed_at')
    list_filter = ('status',)
    search_fields = ('title', 'user__email')
    readonly_fields = ('id', 'created_at', 'updated_at')

@admin.register(ComebackTask)
class ComebackTaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'plan', 'status', 'section', 'priority', 'due_date')
    list_filter = ('status', 'section')
    search_fields = ('title',)