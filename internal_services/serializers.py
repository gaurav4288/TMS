from rest_framework import serializers
from django.utils import timezone
from .models import UserNotifications


class UserNotificationSerializer(serializers.ModelSerializer):
    created_at = serializers.SerializerMethodField()

    class Meta:
        model = UserNotifications
        fields = [
            "id",
            "subject",
            "description",
            "category",
            "is_read",
            "concerned_model",
            "row_id_of_concerned_model",
            "created_at",
        ]

    def get_created_at(self, obj):
        tz = timezone.get_current_timezone()
        return obj.created_at.astimezone(tz).strftime("%d-%m-%Y %H:%M:%S")
