from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'sessions', views.ExpertSessionViewSet, basename='expert-sessions')

urlpatterns = [
    path('experts/', views.ExpertListView.as_view(), name='expert-list'),
    path('experts/match/', views.ExpertMatchView.as_view(), name='expert-match'),
    path('experts/<uuid:id>/', views.ExpertDetailView.as_view(), name='expert-detail'),
    path('experts/<uuid:expert_id>/availability/', views.ExpertAvailabilityView.as_view(), name='expert-availability'),
    path('experts/<uuid:expert_id>/reviews/', views.ExpertReviewListView.as_view(), name='expert-reviews'),
    path('expert/apply/', views.ExpertApplyView.as_view(), name='expert-apply'),
    path('', include(router.urls)),
]