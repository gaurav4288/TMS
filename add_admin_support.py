import json
import os

import django
from django.shortcuts import get_object_or_404
from django.utils import timezone

from admin_constant import config_names, group_names

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "aluabot.settings")
django.setup()

from django.contrib.auth.models import Group
from internal_services.models import (
    tender_management_system_config,
    internal_services_config,
    account_config,
)


def add_groups():
    for name in group_names:
        if not Group.objects.filter(name=name).exists():
            Group.objects.create(name=name)
    print("Successfully added groups")
    return


# This is for first time when someone newly setups the application
def add_config_version_name(type, model):
    for name in config_names:
        if not model.objects.filter(version_name=name).exists():
            model.objects.create(version_name=name)
    print(f"Successfully added {type} Configs")
    return


def add_config_data_with_json(type, model, json_file_path):
    with open(json_file_path, "r") as json_file:
        current_config_data = json.load(json_file)
    config_instance = get_object_or_404(model, version_name="Current Version")
    for key, value in current_config_data.items():
        setattr(config_instance, key, value)
    config_instance.save()
    print(f"Successfully updated {type} Configs Data with json data")


# ---------------------------
# NEW MASTER SETUP FUNCTION
# ---------------------------


def setup_all():
    print("🚀 Starting Full Project Setup...")
    add_groups()
    add_config_version_name("Tender", tender_management_system_config)
    add_config_version_name("Internal Services", internal_services_config)
    add_config_version_name("Account", account_config)
    print("🔥 FULL SETUP COMPLETED")


def call_function(func_name):
    if func_name == "add_groups":
        add_groups()
    elif func_name == "add_tender_config_version_name":
        add_config_version_name("Tender", tender_management_system_config)
    elif func_name == "add_internal_services_config_version_name":
        add_config_version_name("Internal Services", internal_services_config)
    elif func_name == "add_account_config_version_name":
        add_config_version_name("Account", account_config)
    elif func_name == "setup_all":
        setup_all()
    else:
        print("Function '{}' not found.".format(func_name))


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: python add_groups.py <function_name>")
    else:
        func_name = sys.argv[1]
        call_function(func_name)
