from django.urls import path
from . import views

urlpatterns = [
    path('crisis-resources/', views.CrisisResourceListView.as_view(), name='crisis-resources'),
]