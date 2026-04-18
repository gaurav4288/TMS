from django.contrib import admin

from internal_services.models import (
    tender_management_system_config,
    internal_services_config,
    UserNotifications,
    account_config,
)


@admin.register(UserNotifications)
class UserNotificationsAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "created_at",
        "is_read",
        "subject",
        "priority",
        "concerned_model",
        "task_done",
    )


@admin.register(tender_management_system_config)
class TenderManagementSystemAdmin(admin.ModelAdmin):
    list_display = ("version_name", "last_modified_by", "last_modified_on")


@admin.register(internal_services_config)
class InternalServicesConfigAdmin(admin.ModelAdmin):
    list_display = ("version_name", "last_modified_by", "last_modified_on")


@admin.register(account_config)
class AccountConfigAdmin(admin.ModelAdmin):
    list_display = ("version_name", "last_modified_by", "last_modified_on")
