import json
import os


def save_data_to_json_file(file_name: str, app_name: str, json_data):
    with open(f"{app_name}/cache_files//{file_name}.json", 'w') as file:
        json.dump(json_data, file, indent=4)


def read_json_file(file_name: str, app_name: str):
    file_path = f"{app_name}/cache_files/{file_name}.json"
    if not os.path.exists(file_path):
        with open(file_path, 'w') as file:
            json.dump([], file)

    try:
        with open(file_path, 'r') as file:
            return json.load(file)
    except Exception:
        return []
