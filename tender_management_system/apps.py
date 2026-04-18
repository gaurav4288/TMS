from django.apps import AppConfig


class TenderManagementSystemConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "tender_management_system"

    def ready(self):
        import tender_management_system.signals
