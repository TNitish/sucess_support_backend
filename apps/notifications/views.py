
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Notification
from .serializers import (
    NotificationSerializer,
    NotificationPreferenceSerializer,
)
from .services import NotificationService


class NotificationListView(generics.ListAPIView):
    permission_classes = (
        permissions.IsAuthenticated,
    )
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return Notification.objects.filter(
            user=self.request.user
        )


class NotificationMarkReadView(APIView):
    permission_classes = (
        permissions.IsAuthenticated,
    )

    def post(self, request, id):
        try:
            notif = NotificationService.mark_as_read(
                id,
                request.user,
            )

            return Response(
                NotificationSerializer(notif).data,
                status=status.HTTP_200_OK,
            )

        except Notification.DoesNotExist:
            return Response(
                {
                    "error": "Notification not found"
                },
                status=status.HTTP_404_NOT_FOUND,
            )


class NotificationMarkAllReadView(APIView):
    permission_classes = (
        permissions.IsAuthenticated,
    )

    def post(self, request):
        count = NotificationService.mark_all_read(
            request.user
        )

        return Response(
            {
                "marked_read_count": count
            },
            status=status.HTTP_200_OK,
        )


class NotificationPreferenceView(
    generics.RetrieveUpdateAPIView
):
    permission_classes = (
        permissions.IsAuthenticated,
    )
    serializer_class = NotificationPreferenceSerializer

    def get_object(self):
        return NotificationService.get_preferences(
            self.request.user
        )

