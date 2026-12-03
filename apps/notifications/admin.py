from django.contrib import admin
from .models import Notification, NotificationPreference

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'notification_type', 'is_read', 'is_delivered', 'created_at')
    list_filter = ('notification_type', 'is_read', 'is_delivered')
    search_fields = ('title', 'body', 'user__email')

@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ('user', 'push', 'email', 'sms', 'updated_at')
    search_fields = ('user__email',)