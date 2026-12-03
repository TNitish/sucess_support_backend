from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404

from .models import ComebackPlan, ComebackTask
from .serializers import (
    ComebackPlanSerializer,
    ComebackTaskSerializer,
)
from .services import ComebackPlanService
from apps.conversations.services import ConversationService
from apps.conversations.models import Conversation


class ComebackPlanListView(generics.ListAPIView):
    serializer_class = ComebackPlanSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        return ComebackPlan.objects.filter(user=self.request.user)


class ComebackPlanCreateView(generics.CreateAPIView):
    serializer_class = ComebackPlanSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ComebackPlanDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ComebackPlanSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_field = 'id'
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return ComebackPlan.objects.filter(user=self.request.user)


class GeneratePlanView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, id):
        # Ensure conversation exists and belongs to user
        conv = get_object_or_404(Conversation, id=id, user=request.user)

        try:
            analysis = ConversationService.analyze_conversation(id, request.user)
        except Exception:
            return Response(
                {'error': 'Failed to analyze conversation.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        if not analysis:
            return Response(
                {'error': 'Cannot generate plan without analysis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        plan, created = ComebackPlanService.generate_from_analysis(conv, analysis)
        response_status = (
            status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
        return Response(
            ComebackPlanSerializer(plan, context={'request': request}).data,
            status=response_status,
        )


class TaskUpdateView(generics.UpdateAPIView):
    serializer_class = ComebackTaskSerializer
    permission_classes = (permissions.IsAuthenticated,)
    lookup_field = 'id'
    lookup_url_kwarg = 'id'

    def get_queryset(self):
        return ComebackTask.objects.filter(plan__user=self.request.user)


class ProgressView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def get(self, request):
        stats = ComebackPlanService.get_progress(request.user)
        return Response(stats)