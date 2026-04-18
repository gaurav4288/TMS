from django.contrib import admin
from document_data_bot.models import TenderSchema, TenderChangeLog


@admin.register(TenderSchema)
class TenderSchemaAdmin(admin.ModelAdmin):
    list_display = (
        "tender_id",
        "tender_number",
        "title",
        "state",
        "opening_date",
        "closing_date",
        "status",
    )
    list_filter = ("status", "state", "source_portal", "created_at")
    search_fields = ("tender_id", "tender_number", "title", "state")
    readonly_fields = (
        "tender_id",
        "created_at",
        "updated_at",
        "created_by",
        "updated_by",
    )

    fieldsets = (
        (
            "Tender Identification",
            {
                "fields": (
                    "tender_id",
                    "tender_number",
                    "title",
                    "source_portal",
                    "issuing_body",
                )
            },
        ),
        ("Key Dates", {"fields": ("opening_date", "closing_date")}),
        (
            "Location & Address",
            {"fields": ("state", "pincode", "address", "location_of_delivery")},
        ),
        (
            "Financial Details",
            {
                "fields": (
                    "emd_value",
                    "tender_value",
                    "value_derived_through_emd",
                    "minimum_turnover",
                )
            },
        ),
        (
            "Eligibility & Requirements",
            {
                "fields": (
                    "eligibility",
                    "year_of_experience",
                    "past_performance",
                    "profitability_bidder",
                    "other_financial_criteria",
                )
            },
        ),
        (
            "Compliance & Preferences",
            {
                "fields": (
                    "msme_startup_exemption",
                    "cash_rich",
                    "mii_preference",
                    "oem_collaboration",
                    "data_points_oem",
                )
            },
        ),
        (
            "Scope & Delivery",
            {
                "fields": (
                    "supply",
                    "installation",
                    "maintainance",
                    "service",
                    "delivery_timeline",
                    "payment_terms",
                    "pre_bid_meeting_details",
                )
            },
        ),
        (
            "Documentation",
            {"fields": ("documents_required", "description", "pdf_path")},
        ),
        ("Administration", {"fields": ("status", "mindmap_json", "md_text")}),
        (
            "Audit Trail",
            {
                "fields": ("created_by", "created_at", "updated_by", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)


@admin.register(TenderChangeLog)
class TenderChangeLogAdmin(admin.ModelAdmin):
    list_display = ("tender", "changed_by", "created_at")
    readonly_fields = (
        "tender",
        "changed_by",
        "diff",
        "raw_extracted",
        "notes",
        "created_at",
    )
    search_fields = (
        "tender__tender_id",
        "tender__tender_number",
        "changed_by__username",
    )
    list_filter = ("created_at",)
