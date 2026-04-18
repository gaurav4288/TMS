import json
from django.core.serializers.json import DjangoJSONEncoder
from pathlib import Path as path


def update_config_json(config_instance, json_file_path):
    config_dict = {}
    exclude_fields = ["id", "version_name", "last_modified_by", "last_modified_on"]
    for field in config_instance._meta.fields:
        if field.name not in exclude_fields:
            config_dict[field.name] = getattr(config_instance, field.name)

    path(json_file_path).parent.mkdir(parents=True, exist_ok=True)
    try:
        if path(json_file_path).exists():
            with open(json_file_path, "r") as json_file:
                existing_data = json.load(json_file)
        else:
            existing_data = {}

        existing_data.update(config_dict)
        with open(json_file_path, "w") as json_file:
            json.dump(existing_data, json_file, cls=DjangoJSONEncoder, indent=4)

        print(f"Configuration updated successfully in {json_file_path}")
    except Exception as e:
        print(f"Error updating configuration: {e}")
