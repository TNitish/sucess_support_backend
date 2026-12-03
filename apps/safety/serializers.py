from rest_framework import serializers
from .models import CrisisResource

class CrisisResourceSerializer(serializers.ModelSerializer):
    class Meta:
        model = CrisisResource
        fields = ('id', 'country', 'helpline_number', 'helpline_name', 'website')