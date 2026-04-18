from rest_framework import serializers
from .models import TenderSchema
from django.contrib.auth.models import User


class UserSerializer(serializers.ModelSerializer):
    """Serializer for User model"""

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email"]
        read_only_fields = ["id"]


class TenderSchemaSerializer(serializers.ModelSerializer):
    """
    Main serializer for TenderSchema model
    Provides comprehensive tender data serialization
    """

    created_by = UserSerializer(read_only=True)
    updated_by = UserSerializer(read_only=True)
    created_by_id = serializers.PrimaryKeyRelatedField(
        write_only=True, queryset=User.objects.all(), required=False
    )
    updated_by_id = serializers.PrimaryKeyRelatedField(
        write_only=True, queryset=User.objects.all(), required=False
    )

    class Meta:
        model = TenderSchema
        fields = "__all__"

    def validate_tender_number(self, value):
        """Ensure tender_number is unique or allow updates"""
        if value:
            # Check if tender with this number already exists
            instance = self.instance
            if instance:
                # Update case - allow same tender_number
                existing = TenderSchema.objects.filter(tender_number=value).exclude(
                    id=instance.id
                )
            else:
                # Create case - ensure unique
                existing = TenderSchema.objects.filter(tender_number=value)

            if existing.exists():
                raise serializers.ValidationError(
                    "A tender with this tender_number already exists."
                )
        return value

    def to_representation(self, instance):
        """Customize output representation"""
        data = super().to_representation(instance)
        # Convert boolean fields to human-readable format if needed
        return data


class TenderSchemaMindMapSerializer(serializers.ModelSerializer):
    """
    Focused serializer for mindmap data
    """

    created_by = UserSerializer(read_only=True)
    updated_by = UserSerializer(read_only=True)

    class Meta:
        model = TenderSchema
        fields = "__all__"


class TenderSchemaListSerializer(serializers.ModelSerializer):
    """
    Lightweight serializer for list views, with all fields under __all__.
    Summary fields in main response, complete data under __all__ key.
    """

    tender_id = serializers.CharField(read_only=True)

    class Meta:
        model = TenderSchema
        fields = "__all__"

    def to_representation(self, instance):
        # Full representation (all model fields, JSON serializable)
        all_fields = {}
        for field in instance._meta.get_fields():
            field_name = field.name
            # Avoid reverse relations and m2m fields
            if field.auto_created and not field.concrete:
                continue
            value = getattr(instance, field_name, None)
            # Serialize related objects (User, etc.)
            if hasattr(value, "pk") and hasattr(value, "_meta"):
                # Use pk for related objects
                all_fields[field_name] = value.pk
            else:
                try:
                    # Try to JSON serialize, fallback to string
                    import json

                    json.dumps(value)
                    all_fields[field_name] = value
                except Exception:
                    all_fields[field_name] = str(value)

        # Get standard representation (summary fields)
        data = super().to_representation(instance)

        # Add __all__ key with complete data (avoid duplication)
        data["__all__"] = all_fields

        return data