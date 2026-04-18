from django.contrib.auth.models import User
from django.db import models
from django.db.models import JSONField
from django.utils import timezone


class UserNotifications(models.Model):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="UserNotifications_user"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False, verbose_name="Is Read?")
    subject = models.TextField()
    description = models.TextField()
    category = models.TextField()
    priority = models.TextField(
        default="Normal",
        choices=[("Normal", "Normal"), ("High", "High"), ("Urgent", "Urgent")],
    )
    mail_send_timing = JSONField(null=True, blank=True)
    concerned_model = models.TextField(null=True, blank=True)
    row_id_of_concerned_model = models.TextField(null=True, blank=True)
    task_done = models.BooleanField(default=False)

    @staticmethod
    def get_custom_model_name():
        return "user_notifications"


class tender_management_system_config(models.Model):
    version_name = models.CharField(
        max_length=21,
        verbose_name="Version Name",
        choices=[
            ("Current Version", "Current Version"),
            ("Previous Version(-1)", "Previous Version(-1)"),
            ("Previous Version(-2)", "Previous Version(-2)"),
            ("Previous Version(-3)", "Previous Version(-3)"),
            ("Previous Version(-4)", "Previous Version(-4)"),
            ("Previous Version(-5)", "Previous Version(-5)"),
            ("Previous Version(-6)", "Previous Version(-6)"),
            ("Previous Version(-7)", "Previous Version(-7)"),
            ("Previous Version(-8)", "Previous Version(-8)"),
            ("Previous Version(-9)", "Previous Version(-9)"),
            ("Previous Version(-10)", "Previous Version(-10)"),
        ],
    )
    last_modified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tender_management_system_config_last_modified_by",
    )
    last_modified_on = models.DateTimeField(
        verbose_name="Last Modified On", null=True, blank=True
    )
    tender = JSONField(null=True, blank=True)
    miscellaneous = JSONField(null=True, blank=True)

    def __str__(self):
        current_time_zone = timezone.get_current_timezone()
        if self.version_name and self.last_modified_on and self.last_modified_by:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')} by {self.last_modified_by.username})"
        elif self.version_name and self.last_modified_on:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')})"
        elif self.version_name:
            return self.version_name
        else:
            return "Unnamed Version"

    @staticmethod
    def get_custom_model_name():
        return "tender_management_system_config"


class internal_services_config(models.Model):
    version_name = models.CharField(
        max_length=21,
        verbose_name="Version Name",
        choices=[
            ("Current Version", "Current Version"),
            ("Previous Version(-1)", "Previous Version(-1)"),
            ("Previous Version(-2)", "Previous Version(-2)"),
            ("Previous Version(-3)", "Previous Version(-3)"),
            ("Previous Version(-4)", "Previous Version(-4)"),
            ("Previous Version(-5)", "Previous Version(-5)"),
            ("Previous Version(-6)", "Previous Version(-6)"),
            ("Previous Version(-7)", "Previous Version(-7)"),
            ("Previous Version(-8)", "Previous Version(-8)"),
            ("Previous Version(-9)", "Previous Version(-9)"),
            ("Previous Version(-10)", "Previous Version(-10)"),
        ],
    )
    last_modified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="internal_services_config_last_modified_by",
    )
    last_modified_on = models.DateTimeField(
        verbose_name="Last Modified On", null=True, blank=True
    )
    internal_services = JSONField(null=True, blank=True)
    account = JSONField(null=True, blank=True)
    tender_management_system = JSONField(null=True, blank=True)

    miscellaneous = JSONField(null=True, blank=True)

    def __str__(self):
        current_time_zone = timezone.get_current_timezone()
        if self.version_name and self.last_modified_on and self.last_modified_by:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')} by {self.last_modified_by.username})"
        elif self.version_name and self.last_modified_on:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')})"
        elif self.version_name:
            return self.version_name
        else:
            return "Unnamed Version"

    @staticmethod
    def get_custom_model_name():
        return "internal_services_config"


class account_config(models.Model):
    version_name = models.CharField(
        max_length=21,
        verbose_name="Version Name",
        choices=[
            ("Current Version", "Current Version"),
            ("Previous Version(-1)", "Previous Version(-1)"),
            ("Previous Version(-2)", "Previous Version(-2)"),
            ("Previous Version(-3)", "Previous Version(-3)"),
            ("Previous Version(-4)", "Previous Version(-4)"),
            ("Previous Version(-5)", "Previous Version(-5)"),
            ("Previous Version(-6)", "Previous Version(-6)"),
            ("Previous Version(-7)", "Previous Version(-7)"),
            ("Previous Version(-8)", "Previous Version(-8)"),
            ("Previous Version(-9)", "Previous Version(-9)"),
            ("Previous Version(-10)", "Previous Version(-10)"),
        ],
    )
    last_modified_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="account_config_last_modified_by",
    )
    last_modified_on = models.DateTimeField(
        verbose_name="Last Modified On", null=True, blank=True
    )
    account = JSONField(null=True, blank=True)
    user = JSONField(null=True, blank=True)
    role = JSONField(null=True, blank=True)
    permission = JSONField(null=True, blank=True)
    group = JSONField(null=True, blank=True)
    miscellaneous = JSONField(null=True, blank=True)

    def __str__(self):
        current_time_zone = timezone.get_current_timezone()
        if self.version_name and self.last_modified_on and self.last_modified_by:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')} by {self.last_modified_by.username})"
        elif self.version_name and self.last_modified_on:
            return f"{self.version_name} - (Last Modified on: {self.last_modified_on.astimezone(current_time_zone).strftime('%d-%m-%Y %H:%M:%S')})"
        elif self.version_name:
            return self.version_name
        else:
            return "Unnamed Version"

    @staticmethod
    def get_custom_model_name():
        return "account_config"
