import re
from django.db.models import Q
from urllib.parse import unquote
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets
from django.utils.dateparse import parse_datetime
from django.conf import settings
from django.db import transaction
from .models import Tender, SharedField
from django.utils import timezone
from .serializers import TenderSerializer, SharedFieldSerializer
from django.contrib import messages
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import logout
from django.http import HttpResponse, JsonResponse
from django.core.files.storage import FileSystemStorage
from tender_management_system.helper.tender import (
    ActionType,
    parse_path,
    parse_form_data,
    FieldOperations,
    create_stage_field_entry,
    NotificationBuilder,
    process_file_uploads,
    add_tracking_entry,
    validate_stage_access,
    is_stage_locked,
    update_stage_status_for_rejection,
    update_stage_status_for_send_back,
    update_stage_status_for_submission,
)
from internal_services.notifications import notify


from .models import Tender, STAGE_ORDER, STAGE_DEPENDENCIES

import os
import json


# LOCAL FILE STORAGE
UPLOAD_DIR = os.path.join(settings.MEDIA_ROOT, "tender_uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
fs = FileSystemStorage(location=UPLOAD_DIR)


class SharedFieldViewSet(viewsets.ModelViewSet):
    """
    Handles ONLY internal shared field structure & values.
    No Tender logic here.
    """

    queryset = SharedField.objects.all()
    serializer_class = SharedFieldSerializer

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"])
    def add_field(self, request, pk=None):
        shared = self.get_object()

        new_field = request.data.get("new_field")
        raw_path = request.data.get("field_path")  # optional

        if not new_field:
            return Response(
                {"error": "Missing new_field"}, status=status.HTTP_400_BAD_REQUEST
            )

        path = parse_path(raw_path) if raw_path else []

        with transaction.atomic():
            # update metadata
            shared.form_metadata = FieldOperations.insert_field(
                shared.form_metadata,
                path.copy(),
                new_field,
            )

            # create matching stage entry
            stage_entry = create_stage_field_entry(new_field)

            shared.stage_data = FieldOperations.insert_field(
                shared.stage_data,
                path.copy(),
                stage_entry,
            )

            shared.save()

        return Response(SharedFieldSerializer(shared).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["delete"])
    def delete_field(self, request, pk=None):
        shared = self.get_object()

        raw_path = request.data.get("field_path")
        if not raw_path:
            return Response(
                {"error": "Missing field_path"}, status=status.HTTP_400_BAD_REQUEST
            )

        path = parse_path(raw_path)

        with transaction.atomic():
            shared.form_metadata = FieldOperations.delete_field(
                shared.form_metadata,
                path.copy(),
            )

            shared.stage_data = FieldOperations.delete_field(
                shared.stage_data,
                path.copy(),
            )

            shared.save()

        return Response(SharedFieldSerializer(shared).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["patch"])
    def save_data(self, request, pk=None):
        shared = self.get_object()

        raw_data = request.data.get("data")
        form_data = raw_data if isinstance(raw_data, dict) else {}

        if not form_data:
            return Response(
                {"error": "No data to update"}, status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            shared.stage_data = FieldOperations.apply_flat_patch(
                shared.stage_data, form_data
            )
            shared.save()

        return Response(SharedFieldSerializer(shared).data, status=status.HTTP_200_OK)


class TenderPagination(PageNumberPagination):
    page_query_param = "page"
    page_size_query_param = "rows_per_page"


class TenderViewSet(viewsets.ModelViewSet):
    queryset = Tender.objects.all().order_by("-created_at")
    serializer_class = TenderSerializer
    pagination_class = TenderPagination

    def get_serializer_context(self):
        context = super().get_serializer_context()

        context["response_type"] = self.request.query_params.get(
            "response_type", "detail"
        )

        return context

    def get_queryset(self):
        qs = Tender.objects.select_related("tender_schema")
        params = self.request.query_params

        response_type = params.get("response_type")

        if response_type == "logbook":
            qs = qs.filter(status__in=["draft", "in_progress"])

        search = params.get("search")
        if search:
            qs = qs.filter(
                Q(tender_schema__tender_id__icontains=search)
                | Q(tender_schema__title__icontains=search)
                | Q(tender_schema__tender_number__icontains=search)
                | Q(tender_schema__source_portal__icontains=search)
                | Q(tender_schema__state__icontains=search)
                | Q(tender_schema__pincode__icontains=search)
                | Q(status__icontains=search)
            )

        filters_raw = params.get("filters")

        if filters_raw:
            try:
                filter_list = json.loads(filters_raw)

                for f in filter_list:
                    field = f.get("field")
                    type_ = f.get("type")

                    if type_ == "value":
                        value = f.get("value")
                        qs = qs.filter(**{field: value})

                    elif type_ == "date_range":
                        start = f.get("start")
                        end = f.get("end")

                        if start:
                            qs = qs.filter(**{f"{field}__gte": parse_datetime(start)})
                        if end:
                            qs = qs.filter(**{f"{field}__lte": parse_datetime(end)})

            except Exception as e:
                print("❌ FILTER ERROR:", e)

        sort_raw = params.get("sort")

        if sort_raw:
            try:
                sort_list = json.loads(sort_raw)
                ordering = []

                for s in sort_list:
                    field = s.get("field")
                    direction = s.get("direction", "asc")

                    if direction == "desc":
                        ordering.append("-" + field)
                    else:
                        ordering.append(field)

                qs = qs.order_by(*ordering)

            except Exception as e:
                print("❌ SORT ERROR:", e)

        else:
            qs = qs.order_by("-created_at")

        return qs

    def perform_update(self, serializer):
        """Set updated_by on update"""
        serializer.save(updated_by=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        """Retrieve tender details"""
        tender = self.get_object()
        serializer = TenderSerializer(tender, context={"request": request})
        return Response(serializer.data)

    # ============================================================
    # STAGE UPDATE - Main Action
    # ============================================================
    @action(detail=True, methods=["patch"])
    def update_stage(self, request, pk=None):
        """
        Main endpoint for updating tender stages
        Handles: save, submit, reject, send_back, add_field, delete_field
        """
        tender = self.get_object()
        user = request.user
        stage_key = request.data.get("stage_key")
        action_type = request.data.get("action_type")

        # Validate access
        is_valid, error_msg, error_code = validate_stage_access(tender, stage_key, user)
        if not is_valid:
            return Response({"error": error_msg}, status=error_code)

        # Check if locked
        if is_stage_locked(tender, stage_key):
            return Response(
                {"error": f"Stage '{stage_key}' is locked. Editing not allowed."},
                status=400,
            )

        try:
            with transaction.atomic():
                # Route to appropriate handler
                if action_type == ActionType.DELETE_FIELD:
                    return self._delete_field(request, tender, stage_key)

                elif action_type == ActionType.ADD_FIELD:
                    return self._add_field(request, tender, stage_key)
                elif action_type == ActionType.UPDATE_DEADLINE:
                    return self._update_deadline(request, tender, stage_key)
                elif action_type == ActionType.ADD_SHARED_FIELD:
                    return self._add_shared_field(request, tender, stage_key)
                elif action_type == ActionType.DELETE_SHARED_FIELD:
                    return self._delete_shared_field(request, tender)

                else:
                    return self._handle_stage_action(
                        request, tender, stage_key, action_type, user
                    )

        except Exception as e:
            print(f"❌ ERROR in update_stage: {e}")
            return Response({"error": str(e)}, status=500)

    # ============================================================
    # Field Management Actions
    # ============================================================
    def _delete_field(self, request, tender, stage_key):
        """Handle field deletion"""
        raw_path = request.data.get("field_path")
        path = parse_path(raw_path)

        # Update metadata
        tender.form_metadata[stage_key]["fields"] = FieldOperations.delete_field(
            tender.form_metadata[stage_key]["fields"], path.copy()
        )

        # Update stage data
        tender.stage_data[stage_key]["data"] = FieldOperations.delete_field(
            tender.stage_data[stage_key]["data"], path.copy()
        )

        tender.save()
        return self._success_response(tender)

    def _delete_shared_field(self, request, tender):
        """
        Delete a SharedField and remove all references from Tender.
        """

        shared_id = request.data.get("shared_id")
        if not shared_id:
            return Response(
                {"error": "shared_id is required"},
                status=400,
            )

        try:
            shared = SharedField.objects.get(id=shared_id)
        except SharedField.DoesNotExist:
            return Response(
                {"error": "SharedField not found"},
                status=404,
            )

        # 🔒 Validate origin from Tender metadata
        found = False
        origin = None

        for stage, meta in tender.form_metadata.items():
            fields = meta.get("fields", [])
            for field in fields:
                if field.get("type") == "shared_field" and field.get(
                    "shared_id"
                ) == str(shared_id):
                    origin = field.get("origin")
                    found = True
                    break
            if found:
                break

        if not found:
            return Response(
                {"error": "SharedField not linked to this tender"},
                status=400,
            )

        if origin != "dynamic":
            return Response(
                {"error": "Only dynamic shared fields can be deleted"},
                status=403,
            )

        user = request.user

        with transaction.atomic():
            # 1️⃣ Remove references from all stages
            for stage_key in list(tender.form_metadata.keys()):
                # ---- form_metadata ----
                tender.form_metadata[stage_key]["fields"] = [
                    f
                    for f in tender.form_metadata[stage_key]["fields"]
                    if not (
                        f.get("type") == "shared_field"
                        and f.get("shared_id") == str(shared_id)
                    )
                ]

                # ---- stage_data ----
                tender.stage_data[stage_key]["data"] = [
                    d
                    for d in tender.stage_data[stage_key]["data"]
                    if not (
                        d.get("type") == "shared_field"
                        and d.get("shared_id") == str(shared_id)
                    )
                ]

            # 2️⃣ Delete SharedField
            shared.delete()

            tender.updated_by = user
            tender.save()

        return self._success_response(tender)

    def _add_field(self, request, tender, stage_key):
        """Handle adding new field"""
        new_field = request.data.get("new_field")
        raw_path = request.data.get("field_path")

        if not new_field:
            return Response({"error": "Missing new_field"}, status=400)

        path = parse_path(raw_path)

        # Update metadata
        tender.form_metadata[stage_key]["fields"] = FieldOperations.insert_field(
            tender.form_metadata[stage_key]["fields"], path.copy(), new_field
        )

        # Update stage data
        stage_field = create_stage_field_entry(new_field)
        tender.stage_data[stage_key]["data"] = FieldOperations.insert_field(
            tender.stage_data[stage_key]["data"], path.copy(), stage_field
        )

        tender.save()
        return self._success_response(tender)

    def _add_shared_field(self, request, tender, stage_key):
        """
        Create a SharedField and attach it to multiple stages.
        """

        label = request.data.get("label")
        origin = request.data.get("origin", "dynamic")
        required = request.data.get("required", False)
        shared_stages = request.data.get("shared_stages")

        if not label or not shared_stages:
            return Response(
                {"error": "label and shared_stages are required"},
                status=400,
            )

        # Validate stages
        for st in shared_stages:
            if st not in tender.form_metadata:
                return Response(
                    {"error": f"Invalid stage: {st}"},
                    status=400,
                )

        user = request.user

        with transaction.atomic():
            # 1️⃣ Create SharedField
            shared = SharedField.objects.create(
                form_metadata=[],
                stage_data=[],
                created_by=user,
            )

            # 2️⃣ Attach reference to each stage
            for st in shared_stages:
                # ---- form_metadata ----
                tender.form_metadata[st]["fields"].append(
                    {
                        "type": "shared_field",
                        "label": label,
                        "origin": origin,
                        "required": required,
                        "shared_id": str(shared.id),
                        "children": [],
                    }
                )

                # ---- stage_data ----
                tender.stage_data[st]["data"].append(
                    {
                        "name": label,
                        "type": "shared_field",
                        "shared_id": str(shared.id),
                    }
                )

            tender.updated_by = user
            tender.save()

        return self._success_response(tender)

    def _update_deadline(self, request, tender, stage_key):
        """Supervisor-only: update deadline for a stage"""

        # Ensure supervisor only
        user = request.user
        groups = tender.form_metadata[stage_key]["groups"]
        supervisor_groups = [g for g in groups if g.startswith("supervisor_")]

        if not user.groups.filter(name__in=supervisor_groups).exists():
            return Response(
                {"error": "Only supervisor can update deadline"}, status=403
            )

        # Read deadline
        new_deadline = request.data.get("new_deadline")
        if not new_deadline:
            return Response({"error": "Missing new_deadline"}, status=400)

        dt = parse_datetime(new_deadline)
        if not dt:
            return Response({"error": "Invalid datetime format"}, status=400)

        # Save it
        if stage_key not in tender.stage_data:
            return Response({"error": "Invalid stage"}, status=400)

        tender.stage_data[stage_key]["deadline"] = new_deadline
        tender.save()

        return self._success_response(tender)

    # ============================================================
    # Stage Action Handler (Save/Submit/Reject/SendBack)
    # ============================================================
    def _handle_stage_action(self, request, tender, stage_key, action_type, user):
        """Handle save, submit, reject, and send_back actions"""

        # Parse request data
        raw_data = request.data.get("data")
        form_data = parse_form_data(raw_data)
        uploaded_files = request.FILES.getlist("documents")

        stages = tender.stage_data
        meta = tender.form_metadata[stage_key]

        # Process file uploads
        process_file_uploads(stages, stage_key, meta, uploaded_files)

        # Apply form data updates
        if form_data:
            stages[stage_key]["data"] = FieldOperations.apply_flat_patch(
                stages[stage_key]["data"], form_data
            )

        # Handle SAVE action (no status change)
        if action_type == ActionType.SAVE:
            tender.stage_data = stages
            tender.updated_by = user
            tender.save()
            return self._success_response(tender)

        # Track the action
        add_tracking_entry(
            stages, stage_key, user, action_type, request.data.get("comment")
        )

        # Process action and get notification config
        notify_config, final_status = self._process_stage_action(
            stages, stage_key, action_type, tender, user
        )

        # Save changes
        tender.stage_data = stages
        if final_status:
            tender.status = final_status
        tender.updated_by = user
        tender.save()

        # Send notification
        if notify_config:
            notify(
                concerned_model=tender.get_custom_model_name(),
                row_id_of_concerned_model=tender.tender_schema.tender_id,
                **notify_config,
            )

        return self._success_response(tender)

    def _process_stage_action(self, stages, stage_key, action_type, tender, user):
        """
        Process stage action and return notification config

        Returns:
            tuple: (notify_config, final_status)
        """
        notify_config = None
        final_status = None

        if action_type == ActionType.REJECT:
            final_status = update_stage_status_for_rejection(stages, stage_key)
            notify_config = NotificationBuilder.for_rejection(tender, stage_key, user)

        elif action_type == ActionType.SEND_BACK:
            # if stage_key != "price_filling":
            #     raise ValueError("Send Back allowed only in Price & Filling.")

            update_stage_status_for_send_back(stages)
            notify_config = NotificationBuilder.for_send_back(tender, user)

        elif action_type == ActionType.SUBMIT:
            next_stage, final_status = update_stage_status_for_submission(
                stages, stage_key
            )

            if next_stage:
                notify_config = NotificationBuilder.for_submission(
                    tender, stage_key, next_stage, user
                )

        return notify_config, final_status

    # ============================================================
    # Other Actions
    # ============================================================
    @action(detail=True, methods=["patch"])
    def update_form_metadata(self, request, pk=None):
        """Update form metadata structure"""
        tender = self.get_object()
        new_meta = request.data.get("form_metadata")

        if not isinstance(new_meta, dict):
            return Response({"error": "Invalid format"}, status=400)

        tender.form_metadata = new_meta
        tender.save()

        return Response({"status": True, "form_metadata": new_meta})

    @action(detail=True, methods=["get"])
    def active_stages(self, request, pk=None):
        """Get active stages for current user"""
        tender = self.get_object()
        return Response({"active_stages": tender.get_active_stages()})

    # ============================================================
    # Helper Methods
    # ============================================================
    def _success_response(self, tender):
        """Return success response with serialized tender"""
        return Response(
            TenderSerializer(tender, context={"request": self.request}).data
        )
