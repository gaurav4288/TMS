import base64
import datetime
import re
import sys
from io import BytesIO
from itertools import chain

try:
    import cv2

    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None

import numpy as np
from dateutil import parser, tz
from django.contrib.auth.models import User
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.db.models import ManyToManyField
from django.shortcuts import get_object_or_404
from django.utils import timezone
from PIL import Image

from internal_services.constants import EMAIL_ENDPOINT, FIELD_TYPE_MAP
from internal_services.model_maps import MODEL_TO_NAME_MAP, NAME_TO_MODEL_MAP


def get_model_form_metadata(
    model: type(models.Model),
    model_name: str,
    config_model: type(models.Model),
    form_fields: dict,
    post_request_form_fields: list,
    form_status: str | None,
) -> dict:
    """
    Given a model instance and a model name
    """
    config_instance = get_object_or_404(config_model, version_name="Current Version")
    config_field_value = getattr(config_instance, model_name)
    if config_field_value is None:
        raise Exception(f"Config for {model_name} Not found. Please contact the admin.")
    auto_calculate_fields = []
    try:
        auto_calculate_fields = model.auto_calculate_fields()
    except (AttributeError, TypeError):
        pass

    custom_foreign_key = {}

    try:
        custom_foreign_key = model.custom_foreign_key()
    except (AttributeError, TypeError):
        pass

    image_fields = []
    try:
        image_fields = model.image_fields()
    except:
        pass
    metadata = {}
    for group_name, fields in form_fields.items():
        group_metadata = []
        for field_name in fields:
            field = model._meta.get_field(field_name)
            field_metadata = {
                "name": field.name,
                "type": FIELD_TYPE_MAP[field.__class__.__name__],
                "is_type_integer": isinstance(field, models.IntegerField),
                "label": field.verbose_name if field.verbose_name else field.name,
                "read_only": (
                    True
                    if field.name in config_field_value["read_only"]
                    or field.name not in post_request_form_fields
                    else False
                ),
                "auto_calculate": (
                    True if field.name in auto_calculate_fields else False
                ),
            }
            if field.name in image_fields:
                field_metadata["type"] = "image"
                field_metadata["num_max_images"] = (
                    config_field_value["max_num_images"][field.name]
                    if field.name in config_field_value["max_num_images"]
                    else 1
                )

            if (
                "barcode_link" in custom_foreign_key
                and field.name in custom_foreign_key["barcode_link"]
            ):
                field_metadata["type"] = "barcode-link"

            if field.name in config_field_value["options"]:
                field_metadata["type"] = "select"
                field_metadata["choices"] = config_field_value["options"][field.name]
            elif field.choices:
                field_metadata["type"] = "select"
                field_metadata["choices"] = field.choices
            if isinstance(field, models.ForeignKey):
                linked_model = field.related_model
                field_metadata["linked_field_model_name"] = MODEL_TO_NAME_MAP.get(
                    linked_model, None
                )
            if (
                form_status == "withTechnician"
                and field_name in config_field_value["read_only_for_technician"]
            ):
                field_metadata["read_only"] = True
            elif (
                form_status == "withSupervisor"
                and field_name in config_field_value["read_only_for_supervisor"]
            ):
                field_metadata["read_only"] = True
            group_metadata.append(field_metadata)
        metadata[group_name] = group_metadata
    return metadata


def process_form_instance_dict(
    form_instance: models.Model, form_dict: dict, model: type(models.Model)
) -> dict:
    """
    Processes the form instance, handling foreign keys, many-to-many relationships, and date time model keys
    """
    current_time_zone = timezone.get_current_timezone()
    form_fields = model._meta.get_fields()
    for field in form_fields:
        if isinstance(field, models.ForeignKey):
            linked_field_value = getattr(form_instance, field.name)
            if linked_field_value:
                form_dict[field.name] = {
                    "value": linked_field_value.id,
                    "label": str(linked_field_value),
                }
            else:
                form_dict[field.name] = None
        elif isinstance(field, models.ManyToManyField):
            related_objects = getattr(form_instance, field.name).all()
            form_dict[field.name] = [
                {"value": obj.id, "label": str(obj)} for obj in related_objects
            ]
        elif isinstance(field, models.DateTimeField):
            date_time_value = getattr(form_instance, field.name)
            if date_time_value:
                form_dict[field.name] = (
                    date_time_value.astimezone(current_time_zone).strftime(
                        "%Y-%m-%d %H:%M:%S"
                    )
                    if date_time_value
                    else None
                )
            else:
                form_dict[field.name] = None

    return form_dict


def my_custom_model_to_dict(instance, fields=None, exclude=None):
    # modifying the inbuilt django.forms.models.model_to_dict so as to include the editable fields as well and getting names of linked fields instead of id
    opts = instance._meta
    data = {}
    for f in chain(opts.concrete_fields, opts.private_fields, opts.many_to_many):
        # if not getattr(f, "editable", False):
        #     continue
        if fields is not None and f.name not in fields:
            continue
        if exclude and f.name in exclude:
            continue
        if f.__class__.__name__ == "ForeignKey":
            linked_value = getattr(instance, f.name)
            data[f.name] = str(linked_value) if linked_value else None
        elif f.__class__.__name__ == "DurationField":
            data[f.name] = str(f.value_from_object(instance))
        elif isinstance(f, ManyToManyField):
            data[f.name] = [str(item) for item in getattr(instance, f.name).all()]
        else:
            data[f.name] = f.value_from_object(instance)
    return data


def get_all_active_users() -> list:
    users = User.objects.filter(is_active=True).order_by("username")
    return [user.username for user in users]


def get_user_email(user: User) -> str:
    try:
        return user.email if user.email else user.username + EMAIL_ENDPOINT
    except Exception as e:
        return None


def snake_to_pascal_spaced(snake_str: str) -> str:
    return " ".join(word.capitalize() for word in snake_str.split("_"))


def utc_to_ist_convertor(datetime_value=None, format=None):
    try:
        current_time_zone = timezone.get_current_timezone()

        # If datetime_value is a string, parse it
        if isinstance(datetime_value, str):
            datetime_value = parser.parse(datetime_value)

        # If the datetime_value has no timezone, assume it's UTC
        if isinstance(datetime_value, datetime.datetime):
            if datetime_value.tzinfo is None:
                datetime_value = datetime_value.replace(tzinfo=tz.UTC)

            # Convert to IST
            local_datetime = datetime_value.astimezone(current_time_zone)

            # Return formatted or raw datetime
            return local_datetime if format is None else local_datetime.strftime(format)
    except Exception as e:
        print(f"Error converting datetime: {e}")
        return None


def encode_image_to_base64(image, image_type: str) -> str:
    if image_type == "grey":
        if CV2_AVAILABLE:
            _, buffer = cv2.imencode(".jpeg", image)
            image_base64 = base64.b64encode(buffer).decode("utf-8")
            return image_base64
        else:
            # Fallback: convert to PIL and encode
            if image.dtype != np.uint8:
                image = (image * 255).astype(np.uint8)
            image_pil = Image.fromarray(image, mode="L")
            buffered = BytesIO()
            image_pil.save(buffered, format="JPEG")
            img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
            return img_str
    elif image_type == "rgb":
        if image.dtype != np.uint8:
            image = (image * 255).astype(np.uint8)
        image_pil = Image.fromarray(image)
        buffered = BytesIO()
        image_pil.save(buffered, format="JPEG")
        img_str = base64.b64encode(buffered.getvalue()).decode("utf-8")
        return img_str
    else:
        raise TypeError(f"Image type {image_type} not supported")


def convert_pil_image_to_inmemory_file(
    img: Image, image_name: str, image_format: str = "png"
) -> InMemoryUploadedFile:
    output = BytesIO()
    img.save(output, image_format, optimize=True)
    output.seek(0)
    image_file = InMemoryUploadedFile(
        output, "ImageField", image_name, image_format, sys.getsizeof(output), None
    )
    return image_file


def split_numeric_parts(s):
    return [int(text) if text.isdigit() else text for text in re.split(r"(\d+)", s)]


def sort_queryset_by_field(queryset, field_name):
    is_desc = field_name.startswith("-")
    field = field_name.lstrip("-")

    return sorted(
        queryset,
        key=lambda item: split_numeric_parts(str(getattr(item, field))),
        reverse=is_desc,
    )


def get_field_from_config(model_name: str, field_name: str) -> dict | None:
    config_instance = get_object_or_404(
        NAME_TO_MODEL_MAP[model_name], version_name="Current Version"
    )
    return getattr(config_instance, field_name)
