from rest_framework import serializers
from .models import Tender
from functools import lru_cache
from datetime import timedelta
import copy
from django.contrib.auth.models import User
from internal_services.notifications import notify
from internal_services.helper.config_utils import fetch_config_value
from document_data_bot.models import TenderSchema
from tender_management_system.models import SharedField


class SharedFieldSerializer(serializers.ModelSerializer):
    class Meta:
        model = SharedField
        fields = [
            "id",
            "form_metadata",
            "stage_data",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]


class TenderSerializer(serializers.ModelSerializer):
    tender_id = serializers.SerializerMethodField()
    tender_schema_input = serializers.CharField(write_only=True, required=False)
    technical_team = serializers.CharField(write_only=True, required=False)

    form_metadata = serializers.SerializerMethodField()
    stage_data = serializers.SerializerMethodField()
    active_stages = serializers.SerializerMethodField()
    # ===== TenderSchema passthrough fields =====
    title = serializers.SerializerMethodField()
    tender_number = serializers.SerializerMethodField()
    source_portal = serializers.SerializerMethodField()
    opening_date = serializers.SerializerMethodField()
    closing_date = serializers.SerializerMethodField()

    state = serializers.SerializerMethodField()
    pincode = serializers.SerializerMethodField()
    address = serializers.SerializerMethodField()

    emd_value = serializers.SerializerMethodField()
    tender_value = serializers.SerializerMethodField()
    value_derived_through_emd = serializers.SerializerMethodField()
    eligibility = serializers.SerializerMethodField()

    issuing_body = serializers.SerializerMethodField()
    description = serializers.SerializerMethodField()

    delivery_timeline = serializers.SerializerMethodField()
    location_of_delivery = serializers.SerializerMethodField()

    payment_terms = serializers.SerializerMethodField()
    documents_required = serializers.SerializerMethodField()

    supply = serializers.SerializerMethodField()
    maintainance = serializers.SerializerMethodField()
    installation = serializers.SerializerMethodField()
    service = serializers.SerializerMethodField()

    class Meta:
        model = Tender
        exclude = ("tender_schema",)
        read_only_fields = [
            "status",
            "stage_data",
            "form_metadata",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def get_tender_id(self, obj):
        return obj.tender_schema.tender_id

    def get_title(self, obj):
        return self._schema(obj).title

    def get_tender_number(self, obj):
        return self._schema(obj).tender_number

    def get_source_portal(self, obj):
        return self._schema(obj).source_portal

    def get_opening_date(self, obj):
        return self._schema(obj).opening_date

    def get_closing_date(self, obj):
        return self._schema(obj).closing_date

    def get_state(self, obj):
        return self._schema(obj).state

    def get_pincode(self, obj):
        return self._schema(obj).pincode

    def get_address(self, obj):
        return self._schema(obj).address

    def get_emd_value(self, obj):
        return self._schema(obj).emd_value

    def get_tender_value(self, obj):
        return self._schema(obj).tender_value

    def get_value_derived_through_emd(self, obj):
        return self._schema(obj).value_derived_through_emd

    def get_eligibility(self, obj):
        return self._schema(obj).eligibility

    def get_issuing_body(self, obj):
        return self._schema(obj).issuing_body

    def get_description(self, obj):
        return self._schema(obj).description

    def get_delivery_timeline(self, obj):
        return self._schema(obj).delivery_timeline

    def get_location_of_delivery(self, obj):
        return self._schema(obj).location_of_delivery

    def get_payment_terms(self, obj):
        return self._schema(obj).payment_terms

    def get_documents_required(self, obj):
        return self._schema(obj).documents_required

    def get_supply(self, obj):
        return self._schema(obj).supply

    def get_maintainance(self, obj):
        return self._schema(obj).maintainance

    def get_installation(self, obj):
        return self._schema(obj).installation

    def get_service(self, obj):
        return self._schema(obj).service

    def _response_type(self):
        return self.context.get("response_type", "detail")

    def _schema(self, obj):
        return obj.tender_schema

    def _get_forms_structure(self):
        if not hasattr(self, "_cached_forms_structure"):
            success, value = fetch_config_value(
                config_name="tender_management_system_config",
                field_name="tender",  # name of JSONField in model
                nested_key="FORMS_STRUCTURE",  # nested key
            )
            if not success:
                raise Exception(value)
            self._cached_forms_structure = value
        return self._cached_forms_structure

    def _get_technical_role(self):
        if not hasattr(self, "_cached_technical_roles"):
            success, value = fetch_config_value(
                config_name="account_config",
                field_name="role",  # name of JSONField in model
                nested_key="TMS_TECHNICAL_ROLES",  # nested key
            )
            if not success:
                raise Exception(value)
            self._cached_technical_roles = value
        return self._cached_technical_roles

    # ============================================================
    # HELPER METHODS
    # ============================================================
    @staticmethod
    def _get_default_value(field_type):
        if field_type == "checkbox":
            return False
        elif field_type == "file":
            return []
        elif field_type in ["text", "textarea"]:
            return ""
        return None

    def _build_field_data(self, field_meta, existing_value=None):
        name = field_meta["label"]
        field_type = field_meta["type"]

        if existing_value is not None:
            if field_type == "shared_field":
                value = None
                existing_children = []
            else:
                value = existing_value.get("value")
                existing_children = existing_value.get("children", [])
        else:
            value = self._get_default_value(field_type)
            existing_children = []

        children = self._build_stage_data_fields(
            field_meta.get("children", []), existing_children
        )

        return {
            "name": name,
            "value": value,
            "children": children,
            "type": field_type,
        }

    def _build_stage_data_fields(self, fields_meta, existing_values):
        result = []
        existing_lookup = {item["name"]: item for item in existing_values}

        for field_meta in fields_meta:
            name = field_meta["label"]
            existing = existing_lookup.get(name)
            result.append(self._build_field_data(field_meta, existing))

        return result

    def _get_user_groups_cached(self, user):
        if not hasattr(self, "_cached_user_groups"):
            self._cached_user_groups = set(user.groups.values_list("name", flat=True))
        return self._cached_user_groups

    def _has_group_access(self, user, groups):
        user_groups = self._get_user_groups_cached(user)
        return bool(user_groups.intersection(groups))

    # ============================================================
    # CREATE METHOD
    # ============================================================
    def create(self, validated_data):
        request = self.context["request"]
        user = request.user

        # Extract tender_id_write from validated_data
        tender_id = validated_data.pop("tender_schema_input", None)

        if not tender_id:
            raise serializers.ValidationError({"tender_id": "This field is required"})

        try:
            schema = TenderSchema.objects.get(tender_id=tender_id)
        except TenderSchema.DoesNotExist:
            raise serializers.ValidationError({"tender_id": "Invalid tender_id"})

        # 🔒 enforce one-to-one
        if hasattr(schema, "workflow"):
            raise serializers.ValidationError(
                {"error": "Workflow already exists for this tender"}
            )

        forms_structure = self._get_forms_structure()
        technical_team = validated_data.pop("technical_team", None)
        technical_roles_map = self._get_technical_role()

        if technical_team:
            selected_groups = technical_roles_map.get(technical_team)
            if not selected_groups:
                raise serializers.ValidationError(
                    {"technical_team": "Invalid technical team selected"}
                )
            if "tender_technical" in forms_structure:
                forms_structure["tender_technical"]["groups"] = selected_groups

        # 🔥 create Tender with shared PK
        tender = Tender.objects.create(
            tender_schema=schema,
            form_metadata=copy.deepcopy(forms_structure),
            created_by=user,
            updated_by=user,
            **validated_data,
        )

        created_at = tender.created_at
        stage_data = {}

        for key, meta in forms_structure.items():
            deadline = None
            rules = meta.get("time_rules", {})

            if "deadline_after_creation" in rules:
                deadline = created_at + timedelta(days=rules["deadline_after_creation"])
            elif "deadline_before_tender_deadline" in rules:
                deadline = tender.deadline - timedelta(
                    days=rules["deadline_before_tender_deadline"]
                )
            elif rules.get("deadline_at_tender_deadline"):
                deadline = tender.deadline

            stage_data[key] = {
                "status": "in_progress",
                "completed": False,
                "track": [],
                "deadline": deadline.isoformat() if deadline else None,
                "data": self._build_stage_data_fields(meta["fields"], []),
            }

        tender.stage_data = stage_data
        tender.save()

        schema.status = "forwarded"
        schema.save()
        return tender

    # ============================================================
    # SERIALIZER METHODS
    # ============================================================
    def get_form_metadata(self, obj):
        rt = self._response_type()

        if rt == "datatable":
            return obj.form_metadata

        if rt == "logbook":
            return {}

        user = self.context["request"].user
        user_groups = self._get_user_groups_cached(user)

        result = {}
        for stage, meta in obj.form_metadata.items():
            if not self._has_group_access(user, meta["groups"]):
                continue

            supervisor_groups = {
                g for g in meta["groups"] if g.startswith("supervisor_")
            }

            stage_meta = meta.copy()
            stage_meta["is_supervisor"] = bool(
                user_groups.intersection(supervisor_groups)
            )

            result[stage] = stage_meta

        return result

    def get_stage_data(self, obj):
        rt = self._response_type()

        if rt == "datatable":
            return obj.stage_data

        if rt == "logbook":
            return {}

        user = self.context["request"].user
        filtered = {}

        for stage_key, stage_info in obj.stage_data.items():
            meta = obj.form_metadata.get(stage_key)
            if not meta:
                continue

            if not self._has_group_access(user, meta["groups"]):
                continue

            filtered[stage_key] = {
                "status": stage_info["status"],
                "completed": stage_info["completed"],
                "track": stage_info["track"],
                "deadline": stage_info.get("deadline"),
                "data": self._build_stage_data_fields(
                    meta["fields"], stage_info.get("data", [])
                ),
            }

        return filtered

    def get_active_stages(self, obj):
        user = self.context["request"].user
        return [
            stage
            for stage in obj.get_active_stages()
            if self._has_group_access(user, obj.form_metadata[stage]["groups"])
        ]
