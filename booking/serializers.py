from rest_framework import serializers
from .models import TimeSlot
from django.db.models import Q
from users.models import CustomUser


class PartnerInfoSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ("id", "first_name", "phonenumber", "address")

class TimeSlotSerializer(serializers.ModelSerializer):

    partner = PartnerInfoSerializer(read_only=True)

    class Meta:
        model = TimeSlot
        fields = "__all__"
        read_only_fields = ("partner",)
