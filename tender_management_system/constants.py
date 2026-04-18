STAGE_GROUP_MAP = {
    "tender_checklist": "tender_checklist",
    "tender_technical": "tender_technical",
    "tender_supply_chain": "tender_supply_chain",
    "price_filling": "price_filling",
    "final_submission": "final_submission",
}

SUPERVISOR_GROUP_MAP = {
    "tender_checklist": "supervisor_tender_checklist",
    "tender_technical": "supervisor_tender_technical",
    "tender_supply_chain": "supervisor_tender_supply_chain",
    "price_filling": "supervisor_price_filling",
    "final_submission": "supervisor_final_submission",
}


FORMS_STRUCTURE = {
    "tender_checklist": {
        "label": "Tender Checklist",
        "order": 1,
        "groups": ["tender_checklist", "supervisor_tender_checklist"],
        "actions": {"submit": True, "reject": True, "send_back": False},
        "time_rules": {"deadline_after_creation": 4},
        "fields": [
            {
                "label": "Eligibility Verified",
                "type": "checkbox",
                "required": True,
                "origin": "system",
                "children": [],
            },
            {
                "label": "Documents Verified",
                "type": "checkbox",
                "required": True,
                "origin": "system",
                "children": [],
            },
            {
                "label": "Remarks",
                "type": "textarea",
                "required": True,
                "origin": "system",
            },
            {
                "label": "Checklist Document",
                "type": "file",
                "required": True,
                "origin": "system",
            },
        ],
    },
    "tender_technical": {
        "label": "Tender Technical",
        "order": 2,
        "groups": ["tender_technical", "supervisor_tender_technical"],
        "actions": {"submit": True, "reject": False, "send_back": False},
        "time_rules": {"deadline_after_creation": 4},
        "fields": [
            {
                "label": "BOQ Prepared",
                "type": "checkbox",
                "required": True,
                "origin": "system",
                "children": [],
            },
            {
                "label": "Technical Summary",
                "type": "textarea",
                "required": True,
                "origin": "system",
            },
            {
                "label": "Technical Document",
                "type": "file",
                "required": True,
                "origin": "system",
            },
        ],
    },
    "customer_connection": {
        "label": "Customer Connection",
        "order": 3,
        "groups": ["customer_connection", "supervisor_customer_connection"],
        "actions": {"submit": True, "reject": False, "send_back": False},
        "time_rules": {"deadline_after_creation": 5},
        "fields": [
            {
                "label": "Call Done",
                "type": "checkbox",
                "required": True,
                "origin": "system",
                "children": [],
            },
            {
                "label": "Meeting Notes",
                "type": "textarea",
                "required": True,
                "origin": "system",
            },
        ],
    },
    "tender_supply_chain": {
        "label": "Supply Chain",
        "order": 4,
        "groups": ["tender_supply_chain", "supervisor_tender_supply_chain"],
        "actions": {"submit": True, "reject": False, "send_back": False},
        "time_rules": {"deadline_after_creation": 4},
        "fields": [
            {
                "label": "Vendors Found",
                "type": "checkbox",
                "required": True,
                "origin": "system",
                "children": [],
            },
            {
                "label": "Cost Estimate",
                "type": "number",
                "required": True,
                "origin": "system",
            },
        ],
    },
    "price_filling": {
        "label": "Price & Filling",
        "order": 5,
        "groups": ["price_filling", "supervisor_price_filling"],
        "actions": {"submit": True, "reject": True, "send_back": True},
        "time_rules": {"deadline_before_tender_deadline": 5},
        "fields": [
            {
                "label": "Final Price",
                "type": "number",
                "required": True,
                "origin": "system",
            },
            {
                "label": "Price Sheet",
                "type": "file",
                "required": True,
                "origin": "system",
            },
        ],
    },
    "final_submission": {
        "label": "Final Submission",
        "order": 6,
        "groups": ["final_submission", "supervisor_final_submission"],
        "actions": {"submit": True, "reject": False, "send_back": False},
        "time_rules": {"deadline_at_tender_deadline": True},
        "fields": [
            {
                "label": "Submission Proof",
                "type": "file",
                "required": True,
                "origin": "system",
            },
        ],
    },
}
