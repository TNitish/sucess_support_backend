from django.urls import path
from . import views

urlpatterns = [
    path('categories/', views.CategoryListView.as_view(), name='categories'),
    path('ai-experts/', views.AIExpertListView.as_view(), name='ai-experts'),
    path('ai-experts/<slug:slug>/', views.AIExpertDetailView.as_view(), name='ai-expert-detail'),
    path('conversations/', views.StartConversationView.as_view(), name='start-conversation'),
    path('conversations/list/', views.ConversationListView.as_view(), name='conversations-list'),
    path('conversations/<uuid:id>/', views.ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<uuid:id>/messages/', views.ConversationMessagesView.as_view(), name='messages-list'),
    path('conversations/<uuid:id>/messages/', views.SendMessageView.as_view(), name='send-message'),
    path('conversations/<uuid:id>/analyze/', views.AnalyzeConversationView.as_view(), name='analyze'),
    path('conversations/<uuid:id>/comeback-plan/', views.GenerateComebackPlanView.as_view(), name='comeback-plan'),
    path('conversations/<uuid:id>/end/', views.EndConversationView.as_view(), name='end-conversation'),
    path('conversations/free-check/', views.FreeSessionCheckView.as_view(), name='free-check'),
]