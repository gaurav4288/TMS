group_names = [
    "config_admin",
    "tender_checklist",
    "tender_technical_1",
    "tender_technical_2",
    "tender_technical_3",
    "customer_connection",
    "tender_supply_chain",
    "price_filling",
    "final_submission",
    "supervisor_tender_checklist",
    "supervisor_tender_technical_1",
    "supervisor_tender_technical_2",
    "supervisor_tender_technical_3",
    "supervisor_tender_supply_chain",
    "supervisor_customer_connection",
    "supervisor_price_filling",
    "supervisor_final_submission",
    "tender_create",
]

config_names = [
    "Previous Version(-1)",
    "Previous Version(-2)",
    "Previous Version(-3)",
    "Previous Version(-4)",
    "Previous Version(-5)",
    "Previous Version(-6)",
    "Previous Version(-7)",
    "Previous Version(-8)",
    "Previous Version(-9)",
    "Previous Version(-10)",
    "Current Version",
]

current_tender_config_data = {
    "tender_checklist": {
        "label": "Tender Checklist",
        "group": "tender_checklist",
        "start_offset": 2,
        "end_offset": 4,
        "fields": [
            {
                "name": "document_verified",
                "label": "Documents Verified",
                "type": "checkbox",
            },
            {"name": "remarks", "label": "Remarks", "type": "textarea"},
        ],
    },
    "tender_technical": {
        "label": "Tender Technical",
        "group": "tender_technical",
        "start_offset": 3,
        "end_offset": 4,
        "fields": [
            {"name": "boq_uploaded", "label": "BOQ Uploaded", "type": "checkbox"},
            {
                "name": "technical_summary",
                "label": "Technical Summary",
                "type": "textarea",
            },
        ],
    },
    "tender_supply_chain": {
        "label": "Tender Supply Chain",
        "group": "tender_supply_chain",
        "start_offset": 3,
        "end_offset": 4,
        "fields": [
            {
                "name": "vendors_selected",
                "label": "Vendors Selected",
                "type": "checkbox",
            },
            {"name": "notes", "label": "Notes", "type": "textarea"},
        ],
    },
    "price_filling": {
        "label": "Price & Filling",
        "group": "price_filling",
        "start_offset": 5,
        "end_offset": -5,
        "fields": [
            {"name": "pricing_done", "label": "Pricing Done", "type": "checkbox"},
            {"name": "approval_doc", "label": "Upload Approval Doc", "type": "file"},
        ],
    },
    "final_submission": {
        "label": "Final Submission",
        "group": "final_submission",
        "start_offset": 5,
        "end_offset": 0,
        "fields": [
            {"name": "submission_done", "label": "Final Submitted", "type": "checkbox"},
            {"name": "remarks", "label": "Remarks", "type": "textarea"},
        ],
    },
}
