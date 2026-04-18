from django.apps import apps
from django.contrib.auth.models import User

NAME_TO_MODEL_MAP = {"user": User}

MODEL_TO_NAME_MAP = {User: "user"}
MODEL_TO_TECHNICIAN_GROUP_MAP = {}
MODEL_TO_SUPERVISOR_GROUP_MAP = {}
for app_config in apps.get_app_configs():
    if app_config.name in ["tender_management_system", "internal_services", "accounts"]:
        for model in app_config.get_models():
            custom_model_name = model.get_custom_model_name()
            NAME_TO_MODEL_MAP[custom_model_name] = model
            MODEL_TO_NAME_MAP[model] = custom_model_name
            

            try:
                MODEL_TO_TECHNICIAN_GROUP_MAP[custom_model_name] = (
                    model.get_technician_group_name()
                )
            except Exception as e:
                pass

            try:
                MODEL_TO_SUPERVISOR_GROUP_MAP[custom_model_name] = (
                    model.get_supervisor_group_name()
                )
            except Exception as e:
                pass
