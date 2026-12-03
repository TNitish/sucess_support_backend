from rest_framework import generics, permissions
from .models import CrisisResource
from .serializers import CrisisResourceSerializer

class CrisisResourceListView(generics.ListAPIView):
    permission_classes = (permissions.AllowAny,)
    serializer_class = CrisisResourceSerializer

    def get_queryset(self):
        queryset = CrisisResource.objects.filter(is_active=True)
        country = self.request.query_params.get('country')
        if country:
            queryset = queryset.filter(country__iexact=country)
        return queryset