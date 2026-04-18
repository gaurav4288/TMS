import json

from pathlib import Path as path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from rest_framework.decorators import api_view

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .serializers import UserNotificationSerializer
from internal_services.helper.config_utils import fetch_config_value


from internal_services.forms import (
    TenderManagementSystemConfigForm,
    InternalServicesConfigUpdateForm,
    AccountConfigUpdateForm,
)
from internal_services.model_maps import NAME_TO_MODEL_MAP
from internal_services.models import (
    UserNotifications,
    tender_management_system_config,
    internal_services_config,
    account_config,
)
from internal_services.notifications import notify
from internal_services.update_config_json import update_config_json
from internal_services.view import document_upload


@login_required
def config(request):
    if not request.user.groups.filter(name="config_admin").exists():
        return JsonResponse(
            {
                "error": "You dont have permission to view this. Kindly contact admin if you think this is a mistake."
            }
        )
    config_version = request.GET.get("config_version", "")
    return render(
        request, "internal_services/config.html", {"pre_config_version": config_version}
    )


@login_required
def config_versions(request):
    try:
        if not request.user.groups.filter(name="config_admin").exists():
            return JsonResponse(
                {
                    "status": False,
                    "error": "You dont have permission to view this. Kindly contact admin if you think this is a mistake.",
                }
            )
        config_type = request.GET.get("config")
        if config_type == "tender_management_system_config":
            configs = tender_management_system_config.objects.all().order_by(
                "-last_modified_on"
            )
        elif config_type == "internal_services_config":
            configs = internal_services_config.objects.all().order_by(
                "-last_modified_on"
            )
        elif config_type == "account_config":
            configs = account_config.objects.all().order_by("-last_modified_on")
        else:
            return JsonResponse(
                {
                    "status": False,
                    "error": f"The selected config:{config_type} does not exists",
                }
            )
        data = []
        current_time_zone = timezone.get_current_timezone()
        for config in configs:
            data.append(
                {
                    "config_version": config.version_name,
                    "last_modified_on": (
                        config.last_modified_on.astimezone(current_time_zone).strftime(
                            "%d-%m-%Y %H:%M:%S"
                        )
                        if config.last_modified_on
                        else "-"
                    ),
                    "last_modified_by": (
                        config.last_modified_by.username
                        if config.last_modified_by
                        else "-"
                    ),
                }
            )
        return JsonResponse({"status": True, "queries": data})
    except Exception as e:
        return JsonResponse({"status": False, "error": str(e)})


@login_required
def update_config(request, config_type, version_name):
    if not request.user.groups.filter(name="config_admin").exists():
        return JsonResponse(
            {
                "error": "You dont have permission to view this. Kindly contact admin if you think this is a mistake."
            }
        )
    if config_type == "tender_management_system_config":
        config_model = tender_management_system_config
        config_form = TenderManagementSystemConfigForm
        # json_file_path = path.cwd() / "internal_services/tender_management_system_config_file.json"
    elif config_type == "internal_services_config":
        config_model = internal_services_config
        config_form = InternalServicesConfigUpdateForm
        # json_file_path = path.cwd() / "internal_services/internal_services_config_file.json"
    elif config_type == "account_config":
        config_model = account_config
        config_form = AccountConfigUpdateForm
        # json_file_path = path.cwd() / "internal_services/account_config_file.json"
    else:
        messages.error(request, f"The selected config:{config_type} does not exists")
        return redirect("config")
    form_instance = get_object_or_404(config_model, version_name=version_name)
    edit_access = True if version_name == "Current Version" else False
    if request.method == "GET":
        form = config_form(edit_access=edit_access, instance=form_instance)
        return render(
            request,
            "internal_services/update_config.html",
            {"form": form, "config": form_instance},
        )
    elif request.method == "POST":
        try:
            mutable_post_data = request.POST.copy()
            for key, value in mutable_post_data.items():
                try:
                    mutable_post_data[key] = json.loads(value)
                except ValueError:
                    # this occur when json.loads(value) fails to parse the JSON string stored in value. #TODO: log
                    pass

            form = config_form(
                mutable_post_data, instance=form_instance, edit_access=edit_access
            )
            if form.is_valid():
                config_to_be_deleted = get_object_or_404(
                    config_model, version_name="Previous Version(-10)"
                )
                config_to_be_deleted.delete()

                prev_configs = config_model.objects.exclude(version_name=version_name)
                for config in prev_configs:
                    if config.version_name != "Previous Version(-10)":
                        name = config.version_name.split("-")
                        config.version_name = f"{name[0]}-{str(int(name[1][:-1])+1)})"
                        config.save()
                prev_config = get_object_or_404(
                    config_model, version_name="Current Version"
                )
                prev_config.version_name = "Previous Version(-1)"
                prev_config.save()
                new_config = form.save(commit=False)
                new_config.pk = None
                new_config.version_name = "Current Version"
                new_config.last_modified_by = request.user
                new_config.last_modified_on = timezone.now()
                new_config.save()

                # update_config_json(new_config, json_file_path)

                messages.success(request, "Config is updated Successfully")
                return redirect(
                    f"/internal_services/config/?config_version={config_type}"
                )
            else:
                form = config_form(
                    request.POST, instance=form_instance, edit_access=edit_access
                )
                return render(
                    request,
                    "internal_services/update_config.html",
                    {"form": form, "config": form_instance},
                )
        except Exception as e:
            return JsonResponse({"error": str(e)})


@login_required
def revert_config(request):
    if request.method == "DELETE":
        try:
            config_type = request.GET.get("config_type")
            if config_type == "tender_management_system_config":
                config_model = tender_management_system_config
            elif config_type == "internal_services_config":
                config_model = internal_services_config
            elif config_type == "account_config":
                config_model = account_config
            else:
                return JsonResponse(
                    {
                        "status": False,
                        "error": f"The selected config:{config_type} does not exists",
                    }
                )
            configs = config_model.objects.all()
            for config in configs:
                if config.version_name == "Current Version":
                    config.delete()
                else:
                    if config.version_name == "Previous Version(-1)":
                        config.version_name = "Current Version"
                    else:
                        name = config.version_name.split("-")
                        config.version_name = f"{name[0]}-{str(int(name[1][:-1])-1)})"
                    config.save()
            new_object = config_model.objects.create(
                version_name="Previous Version(-10)", last_modified_by=request.user
            )
            new_object.save()
            return JsonResponse({"status": True})
        except Exception as e:
            return JsonResponse({"status": False, "error": str(e)})


@login_required
def get_config_params(request):
    if request.method == "GET":
        config_name = request.GET.get("config_name", "")
        config_field = request.GET.get("config_field", "")
        nested_key = request.GET.get("nested", None)

        success, result = fetch_config_value(
            config_name=config_name,
            field_name=config_field,
            nested_key=nested_key,
        )

        if success:
            return JsonResponse(result, safe=False)
        else:
            return JsonResponse(
                {
                    "error": result,
                },
                status=400,
            )


class UserNotificationsView(APIView):
    permission_classes = [IsAuthenticated]

    # -------------------------------------------
    # GET — Fetch all notifications for the user
    # -------------------------------------------
    def get(self, request):
        try:
            qs = UserNotifications.objects.filter(user=request.user).order_by(
                "-created_at"
            )

            serializer = UserNotificationSerializer(qs, many=True)
            return Response(serializer.data)

        except Exception as e:
            return Response({"error": str(e)}, status=500)

    # -------------------------------------------
    # POST — Mark a notification as read
    # -------------------------------------------
    def post(self, request):
        try:
            notif_id = request.data.get("id")
            if not notif_id:
                return Response(
                    {"status": False, "error": "Notification ID required"}, status=400
                )

            notif = get_object_or_404(UserNotifications, id=notif_id, user=request.user)

            notif.is_read = True
            notif.save()

            return Response({"status": True})

        except Exception as e:
            return Response({"error": str(e)}, status=500)


@login_required
def search_linked_fields(request):
    if request.method == "GET":
        query = request.GET.get("search", "")
        model_name = request.GET.get("model_name")
        search_fields = json.loads(request.GET.get("search_fields", "[]"))
        retrieve_fields = json.loads(request.GET.get("retrieve_fields", "[]"))
        sort_by = request.GET.get("sort_by", "")

        if model_name in NAME_TO_MODEL_MAP:
            model = NAME_TO_MODEL_MAP[model_name]
            queryset = model.objects.all()

            excluded_params = [
                "search",
                "model_name",
                "search_fields",
                "retrieve_fields",
                "sort_by",
            ]
            filter_params = {}

            for key, value in request.GET.items():
                if key not in excluded_params:
                    if value.lower() == "true":
                        filter_params[key] = True
                    elif value.lower() == "false":
                        filter_params[key] = False
                    else:
                        filter_params[key] = value

            if filter_params:
                queryset = queryset.filter(**filter_params)

            if query.strip():
                if search_fields:
                    q_object = Q()
                    for field in search_fields:
                        q_object |= Q(**{f"{field}__icontains": query})
                    queryset = queryset.filter(q_object)
                else:
                    search_field = "unique_custom_id"
                    if hasattr(model, "default_model_search_field"):
                        search_field = model.default_model_search_field()
                    filter_kwargs = {f"{search_field}__icontains": query}
                    queryset = queryset.filter(**filter_kwargs)

            if sort_by:
                is_desc = sort_by.startswith("-")
                field_name = sort_by[1:] if is_desc else sort_by
                if hasattr(model, field_name):
                    queryset = queryset.order_by(sort_by)

            response = []
            for count, instance in enumerate(queryset):
                data = {"value": instance.id, "label": str(instance)}

                for field in retrieve_fields:
                    if hasattr(instance, field):
                        data[field] = getattr(instance, field)

                response.append(data)
                if count >= 50:
                    break

            return JsonResponse({"status": True, "data": response})
        else:
            return JsonResponse(
                {"status": False, "error": f"Model: {model_name} does not exist."}
            )


@login_required
@api_view(["POST"])
def upload_documents_to_local(request, app_name, field_name, key):
    return document_upload.upload_documents_local(request, app_name, field_name, key)


@login_required
@api_view(["DELETE"])
def delete_documents_from_local(
    request, app_name, field_name, key, document_name_uploaded
):
    return document_upload.delete_documents_local(
        app_name, field_name, key, document_name_uploaded
    )


@login_required
@api_view(["GET"])
def get_documents_from_local(
    request, app_name, field_name, key, document_name_uploaded
):
    return document_upload.get_documents_local(
        app_name, field_name, key, document_name_uploaded
    )
