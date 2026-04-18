from django.shortcuts import get_object_or_404
from internal_services.models import (
    tender_management_system_config,
    account_config,
    internal_services_config,
)

CONFIG_MODEL_MAP = {
    "tender_management_system_config": tender_management_system_config,
    "internal_services_config": internal_services_config,
    "account_config": account_config,
    # future models yaha add kar dena
}


def fetch_config_value(
    config_name: str, field_name: str, nested_key: str | None = None
):
    """
    - config_name: which config model (e.g. 'tender_management_system_config')
    - field_name: which field on that model (e.g. 'tender')
    - nested_key: optional key inside that field if it's a dict/JSON (e.g. 'FORMS_STRUCTURE')

    Returns: (success: bool, value_or_error: Any)
    """

    # 1. Model validate
    model = CONFIG_MODEL_MAP.get(config_name)
    if not model:
        return False, f"Config model '{config_name}' does not exist."

    # 2. Field validate
    model_fields = [f.name for f in model._meta.get_fields()]
    if field_name not in model_fields:
        return False, f"Field '{field_name}' not found in '{config_name}'."

    # 3. Instance lao (Current Version)
    instance = get_object_or_404(model, version_name="Current Version")

    # 4. Raw value
    value = getattr(instance, field_name)

    # 5. Agar nested key diya hai toh uska value nikaalo
    if nested_key is not None:
        if isinstance(value, dict):
            if nested_key in value:
                return True, value[nested_key]
            else:
                return (
                    False,
                    f"Key '{nested_key}' not found inside field '{field_name}'.",
                )
        else:
            return (
                False,
                f"Field '{field_name}' is not a dict/JSON, cannot use nested key.",
            )

    # 6. Normal case: pura field ka value return
    return True, value
