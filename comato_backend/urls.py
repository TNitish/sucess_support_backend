from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    # Django Admin
    path("admin/", admin.site.urls),

    # Authentication
    path("api/auth/", include("apps.accounts.urls")),
    #ai
    #path("api/ai/",include("apps.ai.urls")),
    #analytics
    #path("api/analytics",include("apps.analytics.urls")),
    #comeback
    path("api/comeback/",include("apps.comeback.urls")),
    #conversations
    path("api/conversations/",include("apps.conversations.urls")),
    #experts
    path("api/experts/",include("apps.experts.urls")),
    #followups
    path("api/followups/",include("apps.followups.urls")),
    #notifications
    path("api/notifications/",include("apps.notifications.urls")),
    #safety
    path("api/safety/",include("apps.safety.urls")),

]