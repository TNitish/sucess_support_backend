from django.urls import path
from . import views

urlpatterns = [
    path('plans/', views.ComebackPlanListView.as_view(), name='plan-list'),
    path('plans/create/', views.ComebackPlanCreateView.as_view(), name='plan-create'),
    path('plans/<uuid:id>/', views.ComebackPlanDetailView.as_view(), name='plan-detail'),
    path('plans/<uuid:id>/generate/', views.GeneratePlanView.as_view(), name='plan-generate'),
    path('tasks/<uuid:id>/', views.TaskUpdateView.as_view(), name='task-update'),
    path('progress/', views.ProgressView.as_view(), name='progress'),
]