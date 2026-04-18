import json
from django.contrib import admin, messages
from django.urls import path
from django.shortcuts import render, redirect

from .models import Profile, BulkUserUpload
from .forms import BulkUserUploadForm
from .parsers import parse_csv, parse_excel, parse_json
from .services import create_users_bulk_from_admin


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "force_password_reset")
    search_fields = ("user__username", "user__email")
    actions = ["force_password_reset_action"]

    def force_password_reset_action(self, request, queryset):
        queryset.update(force_password_reset=True)

    force_password_reset_action.short_description = "Force password reset"


@admin.register(BulkUserUpload)
class BulkUserUploadAdmin(admin.ModelAdmin):

    def has_add_permission(self, request):
        return True

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        return [
            path("", self.admin_site.admin_view(self.upload_view))
        ] + super().get_urls()

    def upload_view(self, request):
        if request.method == "POST":
            form = BulkUserUploadForm(request.POST, request.FILES)

            if form.is_valid():
                if form.cleaned_data.get("file"):
                    file = form.cleaned_data["file"]
                    filename = file.name.lower()

                    if filename.endswith(".csv"):
                        users = parse_csv(file)
                    elif filename.endswith(".xlsx"):
                        users = parse_excel(file)
                    elif filename.endswith(".json"):
                        users = parse_json(file)
                    else:
                        messages.error(request, "Unsupported file format")
                        return redirect(".")

                else:
                    users = json.loads(form.cleaned_data["json_text"])

                created = create_users_bulk_from_admin(users, request)
                messages.success(request, f"{created} users created successfully")
                return redirect(".")

        else:
            form = BulkUserUploadForm()

        return render(
            request,
            "admin/bulk_user_upload.html",
            {
                "form": form,
                "title": "Bulk User Upload",
            },
        )
