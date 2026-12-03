from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema

from .models import (
    Conversation,
    Message,
    Category,
)

from apps.ai.models import AIExpert

from .serializers import (
    ConversationSerializer,
    MessageSerializer,
    AIExpertSerializer,
    CategorySerializer,
    StartConversationSerializer,
    SendMessageSerializer,
    ConversationAnalysisSerializer,
)

from .services import ConversationService


class CategoryListView(generics.ListAPIView):
    """
    Return all active conversation categories.
    """

    serializer_class = CategorySerializer
    permission_classes = (
        permissions.AllowAny,
    )

    def get_queryset(self):
        return Category.objects.filter(
            is_active=True
        ).order_by("order", "name")


class AIExpertListView(generics.ListAPIView):
    """
    Return all active AI experts.
    """

    serializer_class = AIExpertSerializer
    permission_classes = (
        permissions.AllowAny,
    )

    queryset = AIExpert.objects.filter(
        is_active=True
    ).order_by("order", "name")


class AIExpertDetailView(generics.RetrieveAPIView):
    """
    Return a single AI expert using its slug.
    """

    serializer_class = AIExpertSerializer
    permission_classes = (
        permissions.AllowAny,
    )

    queryset = AIExpert.objects.filter(
        is_active=True
    )

    lookup_field = "slug"


class StartConversationView(APIView):
    """
    Start a new conversation with an AI expert.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    @extend_schema(
        request=StartConversationSerializer,
        responses=ConversationSerializer,
    )
    def post(self, request):
        serializer = StartConversationSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        data = serializer.validated_data

        try:
            conversation = ConversationService.start_conversation(
                user=request.user,
                ai_expert_slug=data["ai_expert_slug"],
                category_id=data.get("category_id"),
                sub_category_id=data.get(
                    "sub_category_id"
                ),
            )

            return Response(
                ConversationSerializer(
                    conversation
                ).data,
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class ConversationListView(generics.ListAPIView):
    """
    Return conversations belonging to the authenticated user.
    """

    serializer_class = ConversationSerializer
    permission_classes = (
        permissions.IsAuthenticated,
    )

    def get_queryset(self):
        return (
            Conversation.objects
            .filter(
                user=self.request.user
            )
            .order_by("-updated_at")
        )


class ConversationDetailView(generics.RetrieveAPIView):
    """
    Return a single conversation belonging to the authenticated user.
    """

    serializer_class = ConversationSerializer
    permission_classes = (
        permissions.IsAuthenticated,
    )

    def get_queryset(self):
        return Conversation.objects.filter(
            user=self.request.user
        )


class ConversationMessagesView(generics.ListAPIView):
    """
    Return messages belonging to a conversation.
    """

    serializer_class = MessageSerializer
    permission_classes = (
        permissions.IsAuthenticated,
    )

    def get_queryset(self):
        conversation = get_object_or_404(
            Conversation,
            id=self.kwargs["id"],
            user=self.request.user,
        )

        return conversation.messages.all().order_by(
            "created_at"
        )


class SendMessageView(APIView):
    """
    Send a message to an existing conversation.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    @extend_schema(
        request=SendMessageSerializer,
    )
    def post(self, request, id):
        serializer = SendMessageSerializer(
            data=request.data
        )

        serializer.is_valid(
            raise_exception=True
        )

        try:
            message = ConversationService.add_message(
                conversation_id=id,
                user=request.user,
                content=serializer.validated_data[
                    "content"
                ],
            )

            return Response(
                {
                    "message": MessageSerializer(
                        message
                    ).data,
                    "status": "processing",
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class EndConversationView(APIView):
    """
    End an existing conversation.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    def post(self, request, id):
        try:
            conversation = ConversationService.end_conversation(
                id,
                request.user,
            )

            return Response(
                ConversationSerializer(
                    conversation
                ).data,
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class AnalyzeConversationView(APIView):
    """
    Analyze an existing conversation.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    def post(self, request, id):
        try:
            analysis = ConversationService.analyze_conversation(
                id,
                request.user,
            )

            if analysis:
                return Response(
                    ConversationAnalysisSerializer(
                        analysis
                    ).data,
                    status=status.HTTP_200_OK,
                )

            return Response(
                {
                    "error": (
                        "Not enough messages "
                        "for analysis"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class GenerateComebackPlanView(APIView):
    """
    Generate a comeback plan from a conversation.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    def post(self, request, id):
        try:
            plan = ConversationService.generate_comeback_plan(
                id,
                request.user,
            )

            from apps.comeback.serializers import (
                ComebackPlanSerializer
            )

            return Response(
                ComebackPlanSerializer(
                    plan
                ).data,
                status=status.HTTP_201_CREATED,
            )

        except Exception as e:
            return Response(
                {
                    "error": str(e)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


class FreeSessionCheckView(APIView):
    """
    Return the authenticated user's free-session status.
    """

    permission_classes = (
        permissions.IsAuthenticated,
    )

    def get(self, request):
        profile = request.user.profile

        free_limit = getattr(
            settings,
            "FREE_SESSION_LIMIT",
            4,
        )

        used = profile.free_sessions_used

        remaining = max(
            0,
            free_limit - used,
        )

        return Response(
            {
                "free_limit": free_limit,
                "used": used,
                "remaining": remaining,
                "has_free": remaining > 0,
            },
            status=status.HTTP_200_OK,
        )