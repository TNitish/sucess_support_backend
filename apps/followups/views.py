from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema
from .models import FollowUp, FollowUpTemplate
from .serializers import (
    FollowUpSerializer, FollowUpTemplateSerializer,
    ScheduleFollowUpSerializer, RespondFollowUpSerializer
)
from .services import FollowUpService

class FollowUpListView(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = FollowUpSerializer

    def get_queryset(self):
        return FollowUp.objects.filter(user=self.request.user)


class FollowUpDetailView(generics.RetrieveAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = FollowUpSerializer

    def get_queryset(self):
        return FollowUp.objects.filter(user=self.request.user)


class ScheduleFollowUpView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=ScheduleFollowUpSerializer)
    def post(self, request):
        serializer = ScheduleFollowUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        followup = FollowUpService.schedule_followup(
            user=request.user,
            follow_up_type=data['follow_up_type'],
            scheduled_for=data['scheduled_for'],
            title=data['title'],
            message_template=data['message_template'],
            conversation=data.get('conversation'),
            expert_session=data.get('expert_session'),
            response_needed=data.get('response_needed', False)
        )
        return Response(FollowUpSerializer(followup).data, status=status.HTTP_201_CREATED)


class RespondFollowUpView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(request=RespondFollowUpSerializer)
    def post(self, request, id):
        followup = FollowUp.objects.get(id=id, user=request.user)
        serializer = RespondFollowUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            followup = FollowUpService.respond_to_followup(
                id, request.user, serializer.validated_data['response']
            )
            return Response(FollowUpSerializer(followup).data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class SkipFollowUpView(APIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, id):
        try:
            followup = FollowUpService.skip_followup(id, request.user)
            return Response(FollowUpSerializer(followup).data)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)


class FollowUpTemplatesView(generics.ListAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = FollowUpTemplateSerializer

    def get_queryset(self):
        return FollowUpService.get_templates()