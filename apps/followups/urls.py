from django.urls import path
from . import views

urlpatterns = [
    path('', views.FollowUpListView.as_view(), name='followup-list'),
    path('schedule/', views.ScheduleFollowUpView.as_view(), name='followup-schedule'),
    path('<uuid:id>/', views.FollowUpDetailView.as_view(), name='followup-detail'),
    path('<uuid:id>/respond/', views.RespondFollowUpView.as_view(), name='followup-respond'),
    path('<uuid:id>/skip/', views.SkipFollowUpView.as_view(), name='followup-skip'),
    path('templates/', views.FollowUpTemplatesView.as_view(), name='followup-templates'),
]