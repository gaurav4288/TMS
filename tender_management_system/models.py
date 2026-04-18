from django.db import models
from django.contrib.auth.models import User
import uuid
from tender_management_system.helper.tender import StageStatus

from document_data_bot.models import TenderSchema


STAGE_ORDER = [
    "tender_checklist",
    "tender_technical",
    "customer_connection",
    "tender_supply_chain",
    "price_filling",
    "final_submission",
]

STAGE_DEPENDENCIES = {
    "tender_checklist": [],
    "tender_technical": [],
    "customer_connection": [],
    "tender_supply_chain": ["tender_technical"],
    "price_filling": ["tender_checklist", "tender_supply_chain"],
    "final_submission": ["price_filling"],
}


class Tender(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("in_progress", "In Progress"),
        ("rejected", "Rejected"),
        ("submitted", "Submitted"),
    ]

    tender_schema = models.OneToOneField(
        TenderSchema,
        on_delete=models.PROTECT,
        primary_key=True,
        related_name="workflow",
        to_field="tender_id",
        db_column="tender_id",
    )

    deadline = models.DateTimeField()

    stage_data = models.JSONField(default=dict, blank=True)

    form_metadata = models.JSONField(default=dict, blank=True)

    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="draft")
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="created_tenders"
    )
    updated_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="updated_tenders"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_active_stages(self):
        active = []
        for stage, deps in STAGE_DEPENDENCIES.items():
            deps_ok = all(
                self.stage_data.get(d, {}).get("status") == StageStatus.SUBMITTED
                for d in deps
            )

            stage_status = self.stage_data.get(stage, {}).get("status")

            if deps_ok and stage_status not in [
                StageStatus.SUBMITTED,
                StageStatus.REJECTED,
            ]:
                active.append(stage)

        return active

    def __str__(self):
        return f"{self.tender_schema.tender_id} – Workflow"

    @staticmethod
    def get_custom_model_name():
        return "tender_management"


class SharedField(models.Model):
    """
    SharedField is a reusable dynamic form component.
    It is ALWAYS created via Tender and NEVER used standalone.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    form_metadata = models.JSONField(default=list, blank=True)
    stage_data = models.JSONField(default=list, blank=True)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name="created_shared_fields"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"SharedField {self.id}"

    @staticmethod
    def get_custom_model_name():
        return "shared_field"
