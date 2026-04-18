from django.db import models
from django.contrib.auth.models import User


def getid():
    last_tender = TenderSchema.objects.all().order_by("created_at").last()
    if last_tender:
        last_id = int(last_tender.tender_id.split("-")[1])
        new_id = f"TNDR-{last_id + 1}"
    else:
        new_id = "TNDR-1001"
    return new_id


class TenderSchema(models.Model):
    tender_id = models.CharField(
        max_length=100, default=getid, unique=True, db_index=True
    )
    tender_number = models.CharField(max_length=255, blank=True, null=True)
    title = models.CharField(max_length=500, blank=True, null=True)
    source_portal = models.CharField(max_length=255, blank=True, null=True)
    opening_date = models.DateTimeField(null=True, blank=True)
    closing_date = models.DateTimeField(null=True, blank=True)

    state = models.CharField(max_length=255, null=True, blank=True, db_index=True)
    pincode = models.CharField(max_length=50, null=True, blank=True)
    address = models.CharField(max_length=500, null=True, blank=True)

    emd_value = models.CharField(max_length=50, blank=True, null=True)
    tender_value = models.CharField(max_length=50, blank=True, null=True)
    value_derived_through_emd = models.BooleanField(default=False)
    eligibility = models.TextField(blank=True, null=True)

    issuing_body = models.CharField(max_length=500, null=True, blank=True)

    description = models.TextField(null=True, blank=True)

    msme_startup_exemption = models.BooleanField(default=False)
    year_of_experience = models.CharField(max_length=255, null=True, blank=True)
    past_performance = models.CharField(max_length=500, null=True, blank=True)
    oem_collaboration = models.BooleanField(default=False)
    data_points_oem = models.TextField(null=True, blank=True)
    minimum_turnover = models.BigIntegerField(null=True, blank=True)
    profitability_bidder = models.CharField(max_length=255, null=True, blank=True)
    other_financial_criteria = models.TextField(null=True, blank=True)
    cash_rich = models.BooleanField(default=False)
    pre_bid_meeting_details = models.TextField(null=True, blank=True)

    delivery_timeline = models.CharField(max_length=255, null=True, blank=True)
    location_of_delivery = models.TextField(null=True, blank=True)

    payment_terms = models.TextField(null=True, blank=True)
    mii_preference = models.BooleanField(default=False)
    documents_required = models.TextField(null=True, blank=True)

    supply = models.BooleanField(default=False)
    maintainance = models.BooleanField(default=False)
    installation = models.BooleanField(default=False)
    service = models.BooleanField(default=False)

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("forwarded", "Forwarded"),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="draft",
    )

    pdf_path = models.JSONField(
        null=True, blank=True
    )
    mindmap_json = models.JSONField(
        null=True, blank=True, help_text="Mind map tree structure"
    )
    md_text = models.TextField(
        null=True,
        blank=True,
        help_text="Extracted markdown/text used for mindmap generation",
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="schema_created_tenders",
    )
    updated_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="schema_updated_tenders",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tender_number} - {self.title}"

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Tender Schemas"


class TenderChangeLog(models.Model):
    """Stores a record of changes made to a TenderSchema on re-uploads or edits."""

    tender = models.ForeignKey(
        TenderSchema, on_delete=models.CASCADE, related_name="change_logs"
    )
    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tender_changes",
    )
    diff = models.JSONField(
        null=True, blank=True, help_text="Field-level old/new values"
    )
    raw_extracted = models.JSONField(
        null=True, blank=True, help_text="Raw extracted payload"
    )
    notes = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "Tender Change Logs"

    def __str__(self):
        return (
            f"ChangeLog for {self.tender.tender_number} @ {self.created_at.isoformat()}"
        )
