from django.conf import settings

from internal_services.models import (
    tender_management_system_config,
    internal_services_config,
    account_config,
)

APP_TO_CONFIG_MAP = {
    "tender_management_system": tender_management_system_config,
    "internal_services": internal_services_config,
    "accounts": account_config,
}

MAX_IMAGE_SIZE_UPLOAD_S3 = 10 * 1024 * 1024  # 10 mb

FIELD_TYPE_MAP = {
    "IntegerField": "number",
    "FloatField": "number",
    "DecimalField": "number",
    "BigAutoField": "number",
    "DateTimeField": "datetime-local",
    "DateField": "date",
    "BooleanField": "switch",
    "ChoiceField": "select",
    "CharField": "text",
    "TextField": "text",  # TODO: change this to textarea
    "DurationField": "text",
    "PrimaryKeyRelatedField": "linked-field",
    "ForeignKey": "linked-field",
    "JSONField": "json",
    "ManyToManyField": "multi-select",
    "URLField": "link",
}

GRAPH_API = "https://graph.microsoft.com/v1.0"
EMAIL_ENDPOINT = "@chakr.in"

# for aluabot
DEFAULT_HEADLINES_API_LIMIT = 50
NUM_MESSAGES_API_LIMIT = 20
ALUA_BOT_USERNAME = settings.ENV("ALUA_BOT_USERNAME")
NUM_MESSAGES_ALUABOT_CONTEXT = 4
NUM_TICKETS_SEND = 9

DATA_TABLE_EXCLUDED_FIELDS = {
    "anode_grain_analysis": [
        "area_stats",
        "equivalent_diameter_stats",
        "orientation_stats",
        "major_axis_length_stats",
        "minor_axis_length_stats",
        "perimeter_stats",
    ]
}
