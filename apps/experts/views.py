from rest_framework import generics, permissions, status, viewsets, serializers
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db import transaction
from django.db.models import Q, Avg
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from .models import Expert, ExpertAvailability, ExpertSession, ExpertReview
from .serializers import (
    ExpertSerializer, ExpertDetailSerializer, ExpertAvailabilitySerializer,
    ExpertSessionSerializer, ExpertSessionCreateSerializer, ExpertReviewSerializer,
    MatchRequestSerializer, ExpertApplySerializer, MatchResultSerializer
)
from .services import MatchingEngine
from rest_framework.pagination import PageNumberPagination


class ExpertPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class ExpertListView(generics.ListAPIView):
    serializer_class = ExpertSerializer
    permission_classes = (permissions.AllowAny,)
    pagination_class = ExpertPagination

    def get_queryset(self):
        queryset = Expert.objects.filter(status='active', verification_status='verified', is_available=True)
        category = self.request.query_params.get('category')
        if category:
            queryset = queryset.filter(categories__slug=category)
        day = self.request.query_params.get('day')
        if day:
            try:
                day_int = int(day)
                if 0 <= day_int <= 6:
                    queryset = queryset.filter(availabilities__day_of_week=day_int, availabilities__is_available=True)
                else:
                    queryset = queryset.none()
            except ValueError:
                queryset = queryset.none()
        return queryset.distinct()


class ExpertDetailView(generics.RetrieveAPIView):
    serializer_class = ExpertDetailSerializer
    permission_classes = (permissions.AllowAny,)
    lookup_field = 'id'

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and hasattr(user, 'expert'):
            return Expert.objects.filter(
                Q(id=user.expert.id) | Q(status='active', verification_status='verified', is_available=True)
            )
        return Expert.objects.filter(status='active', verification_status='verified', is_available=True)


class ExpertAvailabilityView(generics.ListAPIView):
    serializer_class = ExpertAvailabilitySerializer
    permission_classes = (permissions.AllowAny,)

    def get_queryset(self):
        expert_id = self.kwargs.get('expert_id')
        expert = get_object_or_404(Expert, id=expert_id)
        return expert.availabilities.filter(is_available=True)


class ExpertReviewListView(generics.ListAPIView):
    serializer_class = ExpertReviewSerializer
    permission_classes = (permissions.AllowAny,)

    def get_queryset(self):
        expert_id = self.kwargs.get('expert_id')
        expert = get_object_or_404(Expert, id=expert_id)
        return expert.reviews.filter(is_public=True, moderation_status='approved')


class ExpertMatchView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = MatchRequestSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        experts = MatchingEngine.match_experts(
            user=request.user,
            category_slug=serializer.validated_data.get('category_slug'),
            sub_category_slug=serializer.validated_data.get('sub_category_slug'),
            problem_text=serializer.validated_data.get('problem_text'),
            limit=serializer.validated_data.get('limit', 5)
        )
        data = MatchResultSerializer(experts, many=True).data
        return Response(data)


class ExpertSessionViewSet(viewsets.ModelViewSet):
    serializer_class = ExpertSessionSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        if self.request.user.is_staff:
            return ExpertSession.objects.all()
        return ExpertSession.objects.filter(
            Q(user=self.request.user) | Q(expert__user=self.request.user)
        ).distinct()

    def get_serializer_class(self):
        if self.action == 'create':
            return ExpertSessionCreateSerializer
        return ExpertSessionSerializer

    def perform_create(self, serializer):
        expert = serializer.validated_data['expert']
        # Credit check (assuming user.credits)
        if hasattr(self.request.user, 'credits') and self.request.user.credits < expert.price_per_session:
            raise serializers.ValidationError("Insufficient credits")

        session = serializer.save(
            user=self.request.user,
            credits_charged=expert.price_per_session,
            expert_earnings=expert.price_per_session,
            status='REQUESTED'
        )
        # Deduct credits
        if hasattr(self.request.user, 'credits'):
            self.request.user.credits -= expert.price_per_session
            self.request.user.save()

    @action(detail=True, methods=['post'])
    def accept(self, request, pk=None):
        session = self.get_object()
        if session.expert.user != request.user and not request.user.is_staff:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        if session.status != 'REQUESTED':
            return Response({'error': 'Session not in requested state'}, status=status.HTTP_400_BAD_REQUEST)
        session.status = 'ACCEPTED'
        session.save()
        return Response({'status': 'accepted'})

    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        session = self.get_object()
        if session.expert.user != request.user and not request.user.is_staff:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        if session.status != 'ACCEPTED':
            return Response({'error': 'Session not accepted'}, status=status.HTTP_400_BAD_REQUEST)
        session.status = 'IN_PROGRESS'
        session.actual_start = timezone.now()
        session.save()
        return Response({'status': 'started'})

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        session = self.get_object()
        if session.expert.user != request.user and not request.user.is_staff:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        if session.status != 'IN_PROGRESS':
            return Response({'error': 'Session not in progress'}, status=status.HTTP_400_BAD_REQUEST)
        session.status = 'COMPLETED'
        session.actual_end = timezone.now()
        session.save()
        expert = session.expert
        expert.total_sessions += 1
        expert.save()
        return Response({'status': 'completed'})

    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        session = self.get_object()
        if session.user != request.user and session.expert.user != request.user and not request.user.is_staff:
            return Response({'error': 'Not authorized'}, status=status.HTTP_403_FORBIDDEN)
        if session.status in ['COMPLETED', 'CANCELLED', 'EXPIRED']:
            return Response({'error': 'Cannot cancel completed, cancelled, or expired session'}, status=status.HTTP_400_BAD_REQUEST)
        session.status = 'CANCELLED'
        session.save()
        # TODO: refund logic
        return Response({'status': 'cancelled'})

    @action(detail=True, methods=['post'])
    def review(self, request, pk=None):
        session = self.get_object()
        if session.user != request.user:
            return Response({'error': 'Only the user can review'}, status=status.HTTP_403_FORBIDDEN)
        if session.status != 'COMPLETED':
            return Response({'error': 'Session not completed'}, status=status.HTTP_400_BAD_REQUEST)
        if hasattr(session, 'review'):
            return Response({'error': 'Review already exists'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = ExpertReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            user=request.user,
            expert=session.expert,
            session=session,
            moderation_status='approved',
            is_moderated=True
        )
        expert = session.expert
        avg_rating = ExpertReview.objects.filter(expert=expert, moderation_status='approved').aggregate(avg=Avg('rating'))['avg']
        expert.rating = avg_rating or 0.0
        expert.total_reviews = ExpertReview.objects.filter(expert=expert, moderation_status='approved').count()
        expert.save()
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class ExpertApplyView(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = ExpertApplySerializer

    def perform_create(self, serializer):
        if hasattr(self.request.user, 'expert'):
            raise serializers.ValidationError('You already have an expert profile')
        serializer.save(user=self.request.user, verification_status='pending', is_available=False)