from django.utils import timezone
from django.core.files.storage import default_storage as fs


# ============================================================
# CONSTANTS
# ============================================================
class StageStatus:
    """Stage status constants"""

    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    REJECTED = "rejected"
    SENT_BACK = "sent_back"
    REOPENED = "reopened"


class ActionType:
    """Action type constants"""

    SAVE = "save"
    SUBMIT = "submit"
    REJECT = "reject"
    SEND_BACK = "send_back"
    ADD_FIELD = "add_field"
    DELETE_FIELD = "delete_field"
    UPDATE_DEADLINE = "update_deadline"
    ADD_SHARED_FIELD = "add_shared_field"
    DELETE_SHARED_FIELD = "delete_shared_field"


class NotificationCategory:
    """Notification categories"""

    REJECTED = "Tender Rejected"
    SENT_BACK = "Stage Sent Back"
    SUBMITTED = "Stage Submitted"


class NotificationPriority:
    """Notification priorities"""

    HIGH = "High"
    NORMAL = "Normal"
    LOW = "Low"


NEXT_STAGE_MAP = {
    "tender_checklist": "price_filling",
    "tender_technical": "tender_supply_chain",
    "customer_connection": "price_filling",
    "tender_supply_chain": "price_filling",
    "price_filling": "final_submission",
    "final_submission": None,
}

ALL_GROUPS = [
    "tender_checklist",
    "tender_technical",
    "customer_connection",
    "tender_supply_chain",
    "price_filling",
    "final_submission",
    "supervisor_tender_checklist",
    "supervisor_tender_technical",
    "supervisor_customer_connection",
    "supervisor_tender_supply_chain",
    "supervisor_price_filling",
    "supervisor_final_submission",
]


# ============================================================
# PATH PARSING UTILITIES
# ============================================================
def parse_path(path_str):
    """
    Parse field path string into tokens.

    Examples:
        "fields[0].children[2]" -> ["fields", 0, "children", 2]
        "tender_technical.fields[0].children" -> ["fields", 0, "children"]

    Args:
        path_str (str): Path string to parse

    Returns:
        list: List of path tokens (strings and integers)
    """
    tokens = []
    buffer = ""
    i = 0

    while i < len(path_str):
        char = path_str[i]

        if char.isalnum() or char == "_":
            buffer += char
        elif char == "[":
            if buffer:
                tokens.append(buffer)
                buffer = ""
            # Extract number from brackets
            j = i + 1
            num_str = ""
            while j < len(path_str) and path_str[j].isdigit():
                num_str += path_str[j]
                j += 1
            if num_str:
                tokens.append(int(num_str))
            i = j - 1
        elif char == ".":
            if buffer:
                tokens.append(buffer)
                buffer = ""

        i += 1

    if buffer:
        tokens.append(buffer)

    return tokens


# ============================================================
# RECURSIVE FIELD OPERATIONS
# ============================================================
class FieldOperations:
    """Handles recursive operations on nested field structures"""

    @classmethod
    def insert_field(cls, data, path, new_item):
        """
        Insert new field at specified path in nested structure

        Args:
            data (list): Field data list
            path (list): Path tokens to insertion point
            new_item (dict): New field to insert

        Returns:
            list: Updated field data
        """
        if not path:
            data.append(new_item)
            return data

        key = path[0]

        if key == "fields":
            return cls.insert_field(data, path[1:], new_item)

        if isinstance(key, int):
            if key < len(data):
                data[key].setdefault("children", [])
                data[key]["children"] = cls.insert_field(
                    data[key]["children"], path[1:], new_item
                )
            return data

        if key == "children":
            return cls.insert_field(data, path[1:], new_item)

        return data

    @classmethod
    def delete_field(cls, data, path):
        """
        Delete field at specified path in nested structure

        Args:
            data (list): Field data list
            path (list): Path tokens to deletion point

        Returns:
            list: Updated field data
        """
        if not path:
            return data

        key = path[0]

        if key == "fields":
            return cls.delete_field(data, path[1:])

        if isinstance(key, int):
            if key < len(data):
                if len(path) == 1:
                    del data[key]
                else:
                    data[key].setdefault("children", [])
                    data[key]["children"] = cls.delete_field(
                        data[key]["children"], path[1:]
                    )
            return data

        if key == "children":
            return cls.delete_field(data, path[1:])

        return data

    @staticmethod
    def apply_flat_patch(stage_list, flat_data):
        """
        Apply flat key-value updates to nested field structure

        Args:
            stage_list (list): Stage data fields
            flat_data (dict): Flat key-value pairs to apply

        Returns:
            list: Updated stage data
        """
        for key, value in flat_data.items():
            path = parse_path(key)

            if not path or path[0] != "fields":
                continue

            if len(path) < 2:
                continue

            field_index = path[1]
            cursor = stage_list[field_index]
            i = 2

            while i < len(path):
                part = path[i]

                if part == "value":
                    if i + 1 < len(path) and isinstance(path[i + 1], int):
                        array_index = path[i + 1]

                        if not isinstance(cursor.get("value"), list):
                            cursor["value"] = []

                        while len(cursor["value"]) <= array_index:
                            cursor["value"].append({})

                        if i + 2 < len(path):
                            property_name = path[i + 2]
                            cursor["value"][array_index][property_name] = value
                        else:
                            cursor["value"][array_index] = value

                        break
                    else:
                        cursor["value"] = value
                        break

                elif part == "children":
                    cursor.setdefault("children", [])

                    if i + 1 < len(path) and isinstance(path[i + 1], int):
                        child_index = path[i + 1]

                        while len(cursor["children"]) <= child_index:
                            cursor["children"].append(
                                {"name": None, "value": None, "children": []}
                            )

                        cursor = cursor["children"][child_index]
                        i += 2
                    else:
                        i += 1
                else:
                    i += 1

        return stage_list


# ============================================================
# STAGE DATA BUILDERS
# ============================================================
def create_stage_field_entry(field_meta):
    """
    Create stage data entry from field metadata

    Args:
        field_meta (dict): Field metadata

    Returns:
        dict: Stage data entry
    """
    field_type = field_meta.get("type")

    if field_type == "checkbox":
        default_value = False
    elif field_type == "file":
        default_value = []
    else:
        default_value = None

    return {
        "name": field_meta["label"],
        "value": default_value,
        "children": [],
    }


# ============================================================
# NOTIFICATION BUILDERS
# ============================================================
class NotificationBuilder:
    """Builds notification configurations for different tender actions"""

    @staticmethod
    def for_rejection(tender, stage_key, user):
        """
        Build notification for tender rejection

        Args:
            tender: Tender instance
            stage_key (str): Stage being rejected
            user: User performing rejection

        Returns:
            dict: Notification configuration
        """
        user_name = user.get_full_name() or user.username

        return {
            "users": [tender.created_by] if tender.created_by else [],
            "groups": ALL_GROUPS,
            "subject": f"Tender Rejected at {stage_key}",
            "description": f"Tender '{tender.tender_schema.title}' rejected by {user_name}",
            "category": NotificationCategory.REJECTED,
            "priority": NotificationPriority.HIGH,
            "should_send_email": True,
            "email_subject": f"Tender '{tender.tender_schema.title}' Rejected",
            "email_body": f"Tender '{tender.tender_schema.title}' was rejected at stage '{stage_key}'.",
        }

    @staticmethod
    def for_send_back(tender, user):
        """
        Build notification for sending tender back to technical

        Args:
            tender: Tender instance
            user: User performing send back

        Returns:
            dict: Notification configuration
        """
        technical_groups = [
            g
            for g in tender.form_metadata["tender_technical"]["groups"]
            if not g.startswith("supervisor_")
        ]

        user_name = user.get_full_name() or user.username

        return {
            "users": [tender.created_by] if tender.created_by else [],
            "groups": technical_groups,
            "subject": "Stage Sent Back",
            "description": f"Tender '{tender.tender_schema.title}' was sent back to Technical by {user_name}",
            "category": NotificationCategory.SENT_BACK,
            "priority": NotificationPriority.NORMAL,
            "should_send_email": True,
            "email_subject": f"Tender '{tender.tender_schema.title}' Sent Back",
            "email_body": "Tender was sent back to technical stage.",
        }

    @staticmethod
    def for_submission(tender, stage_key, next_stage, user):
        """
        Build notification for stage submission

        Args:
            tender: Tender instance
            stage_key (str): Stage being submitted
            next_stage (str): Next stage in workflow
            user: User performing submission

        Returns:
            dict: Notification configuration
        """
        next_groups = tender.form_metadata[next_stage]["groups"]
        user_name = user.get_full_name() or user.username

        return {
            "users": [tender.created_by] if tender.created_by else [],
            "groups": next_groups,
            "subject": f"Tender Moved to {next_stage}",
            "description": f"Tender '{tender.tender_schema.title}' submitted to {next_stage} by {user_name}",
            "category": NotificationCategory.SUBMITTED,
            "priority": NotificationPriority.NORMAL,
            "should_send_email": True,
            "email_subject": f"Tender '{tender.tender_schema.title}' Submitted",
            "email_body": f"Tender moved to next stage '{next_stage}'.",
        }


# ============================================================
# FILE PROCESSING
# ============================================================
def process_file_uploads(stages, stage_key, meta, uploaded_files):
    """
    Process and store uploaded files for a stage

    Args:
        stages (dict): All stage data
        stage_key (str): Current stage key
        meta (dict): Stage metadata
        uploaded_files (list): List of uploaded files
    """
    for idx, field_meta in enumerate(meta["fields"]):
        if field_meta["type"] == "file":
            if idx >= len(stages[stage_key]["data"]):
                continue

            file_list = stages[stage_key]["data"][idx]["value"]

            for file in uploaded_files:
                filename = fs.save(file.name, file)
                file_list.append(
                    {
                        "document_name": file.name,
                        "document_url": f"/media/tender_uploads/{filename}",
                        "uploaded_at": timezone.now().isoformat(),
                    }
                )


# ============================================================
# TRACKING
# ============================================================
def add_tracking_entry(stages, stage_key, user, action_type, comment=None):
    """
    Add tracking entry for an action

    Args:
        stages (dict): All stage data
        stage_key (str): Current stage key
        user: User performing action
        action_type (str): Type of action
        comment (str, optional): User comment
    """
    stages[stage_key]["track"].append(
        {
            "user": user.username,
            "datetime": timezone.now().isoformat(),
            "action": action_type,
            "comment": comment,
        }
    )


# ============================================================
# VALIDATION HELPERS
# ============================================================
def validate_stage_access(tender, stage_key, user):
    """
    Validate user has access to the stage

    Args:
        tender: Tender instance
        stage_key (str): Stage to validate
        user: User to check

    Returns:
        tuple: (is_valid, error_message, error_code)
    """
    if stage_key not in tender.form_metadata:
        return False, "Invalid stage key", 400

    meta = tender.form_metadata[stage_key]
    if not user.groups.filter(name__in=meta["groups"]).exists():
        return False, "Unauthorized", 403

    return True, None, None


def is_stage_locked(tender, stage_key):
    """
    Check if stage is locked for editing

    Args:
        tender: Tender instance
        stage_key (str): Stage to check

    Returns:
        bool: True if locked
    """
    status = tender.stage_data[stage_key]["status"]
    return status in [StageStatus.SUBMITTED, StageStatus.REJECTED]


# ============================================================
# STAGE STATUS UPDATES
# ============================================================
def update_stage_status_for_rejection(stages, stage_key):
    """
    Update stage status for rejection

    Args:
        stages (dict): All stage data
        stage_key (str): Stage being rejected

    Returns:
        str: Final tender status
    """
    stages[stage_key]["status"] = StageStatus.REJECTED
    return StageStatus.REJECTED


def update_stage_status_for_send_back(stages):
    """
    Update stage status for send back action

    Args:
        stages (dict): All stage data
    """
    # Reopen technical and supply chain
    for st in ["tender_technical", "tender_supply_chain"]:
        stages[st]["status"] = StageStatus.REOPENED
        stages[st]["completed"] = False

    # Mark price_filling as sent back
    stages["price_filling"]["status"] = StageStatus.SENT_BACK
    stages["price_filling"]["completed"] = False


def update_stage_status_for_submission(stages, stage_key):
    """
    Update stage status for submission

    Args:
        stages (dict): All stage data
        stage_key (str): Stage being submitted

    Returns:
        tuple: (next_stage, final_status)
    """
    stages[stage_key]["status"] = StageStatus.SUBMITTED
    stages[stage_key]["completed"] = True

    next_stage = NEXT_STAGE_MAP.get(stage_key)
    final_status = (
        StageStatus.SUBMITTED
        if stage_key == "final_submission"
        else StageStatus.IN_PROGRESS
    )

    return next_stage, final_status


# ============================================================
# DATA PARSING
# ============================================================
def parse_form_data(raw_data):
    """
    Parse form data from request

    Args:
        raw_data: Raw data from request (dict or JSON string)

    Returns:
        dict: Parsed form data
    """
    if isinstance(raw_data, dict):
        return raw_data

    try:
        import json

        return json.loads(raw_data) if raw_data else {}
    except (json.JSONDecodeError, TypeError, ValueError):
        return {}
