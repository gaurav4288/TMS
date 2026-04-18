import sys
from datetime import datetime
from io import BytesIO
from typing import List

from PIL import Image
from dateutil import parser
from django.contrib.auth.models import User
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.db import models
from django.db.models import Q, QuerySet
from django.shortcuts import get_object_or_404
from django.utils import timezone

from internal_services.constants import (
    ALUA_BOT_USERNAME,
    FIELD_TYPE_MAP,
    NUM_MESSAGES_ALUABOT_CONTEXT,
    DATA_TABLE_EXCLUDED_FIELDS,
)
from internal_services.helper import common_utils
from internal_services.model_maps import MODEL_TO_NAME_MAP

IMAGE_FORMAT_MAP = {
    "jpg": "JPEG",
    "jpeg": "JPEG",
    "png": "PNG",
}


def compress_pic(
    image: InMemoryUploadedFile, qual: int, image_format: str
) -> InMemoryUploadedFile:
    picture = Image.open(image)
    output = BytesIO()
    picture.save(output, image_format, optimize=True, quality=qual)
    output.seek(0)
    compressed_image = InMemoryUploadedFile(
        output,
        "ImageField",
        image.name,
        image.content_type,
        sys.getsizeof(output),
        None,
    )
    return compressed_image


def resize_image_to_max_size_avl(
    max_size_bytes: int, image: InMemoryUploadedFile
) -> dict:
    try:
        quality = 95

        image_format = image._name.split(".")[-1]
        if image_format not in ["jpg", "png", "jpeg"]:
            return {"status": False, "error": "Invalid File Format"}

        current_size = image.size
        while current_size > max_size_bytes:
            if quality <= 0:
                return {
                    "status": False,
                    "error": f"File cannot be compressed below the size: {max_size_bytes / 1024} kB",
                }
            image = compress_pic(image, quality, IMAGE_FORMAT_MAP[image_format])
            current_size = image.size
            quality -= 5
        return {"status": True, "file_path": image}
    except Exception as e:
        return {"status": False, "error": str(e)}


def get_model_metadata_for_view_tables(config, model, model_name):
    """
    Gets related models via reverse access for the models Anode and Recovery
    :param config: Expects a model of Config
    :param model: Expects a model whose fields will be extracted to create metadata
    :param model_name: Name of the model
    """
    config_instance = get_object_or_404(config, version_name="Current Version")
    config_field_value = getattr(config_instance, model_name)
    if config_field_value is None:
        raise Exception(f"Config for {model_name} Not found. Please contact the admin.")
    metadata = []
    if config_field_value.get("include_back_trace", False):
        backtrace_details = {
            "name": "backtrace_details_link",
            "type": "link",
            "label": "Backtrace Details",
        }
        metadata.append(backtrace_details)

    model_fields = model._meta.fields + model._meta.many_to_many
    for field in model_fields:
        if field.name not in DATA_TABLE_EXCLUDED_FIELDS.get(
            MODEL_TO_NAME_MAP[model], []
        ):
            d = {
                "name": field.name,
                "type": FIELD_TYPE_MAP[field.__class__.__name__],
                "label": field.verbose_name,
            }
            if field.name in config_field_value["options"]:
                d["choices"] = config_field_value["options"][field.name]
                d["type"] = "select"
            if (
                field.name != "re_dynamic_data_readable" and field.name != "id"
            ):  # TODO: remove this key from DB
                metadata.append(d)

    if model_name == MODEL_TO_NAME_MAP[Anode]:
        metadata += [
            {
                "name": "custom_composition_target",
                "type": "foreign-models",
                "label": "Custom Composition Target",
            },
            {
                "name": "custom_composition_actual",
                "type": "foreign-models",
                "label": "Custom Composition Actual",
            },
            {
                "name": "update_custom_composition",
                "type": "link",
                "label": "Update Custom Composition",
            },
        ]
    elif model_name == MODEL_TO_NAME_MAP[Newsletter]:
        metadata += [
            {"name": "viewers", "type": "foreign-models", "label": "Viewers List"}
        ]
    elif model_name == MODEL_TO_NAME_MAP[MaterialCharacterizationForm]:
        metadata += [
            {
                "name": "update_material_form",
                "type": "link",
                "label": "Update Material Characterization Form",
            }
        ]

    elif model_name == MODEL_TO_NAME_MAP[Recovery]:
        fields_to_add = RecoveryResult.update_form_get_request_fields()["result"]
        result_field_name_map = {}
        result_fields = RecoveryResult._meta.fields
        for field in result_fields:
            result_field_name_map[field.name] = field.verbose_name
        for field in fields_to_add:
            metadata.append(
                {
                    "name": field,
                    "type": "foreign-models",
                    "label": result_field_name_map[field],
                }
            )

    return metadata


def create_query(filterType, dataType, field_name, filter_value):
    range_query = Q()
    if filterType == "range":
        if dataType == "number":
            range_query &= (
                Q(**{f"{field_name}__gte": float(filter_value[0])})
                if filter_value[0] is not None and filter_value[0] != ""
                else Q()
            )
            range_query &= (
                Q(**{f"{field_name}__lte": float(filter_value[1])})
                if filter_value[1] is not None and filter_value[1] != ""
                else Q()
            )
        elif dataType == "date":
            range_query = Q()
            if filter_value[0]:
                date_from = (
                    parser.parse(filter_value[0])
                    .astimezone(timezone.get_current_timezone())
                    .date()
                )
                range_query &= Q(**{f"{field_name}__gte": date_from})

            if filter_value[1]:
                date_to = (
                    parser.parse(filter_value[1])
                    .astimezone(timezone.get_current_timezone())
                    .date()
                )
                range_query &= Q(**{f"{field_name}__lte": date_to})
    return range_query


def get_related_models_data(query_set: QuerySet, model_name: str) -> dict:
    """
    Gets related models via reverse access for the models Anode and Recovery
    :param query_set: Expects an array of instance models
    :param model_name: Name of the model
    """
    data = {}
    for row_obj in query_set:
        additional_fields = {}
        if model_name == MODEL_TO_NAME_MAP[Anode]:
            compositions = row_obj.AnodeCustomComposition_currosponding_anode.all()
            additional_fields["custom_composition_target"] = ", ".join(
                [
                    f"{comp.element_name}: {comp.element_target_percentage}%"
                    for comp in compositions
                ]
            )
            additional_fields["custom_composition_actual"] = ", ".join(
                [
                    f"{comp.element_name}: {comp.element_actual_percentage}%"
                    for comp in compositions
                ]
            )
            if row_obj.submitted or row_obj.is_deleted:
                additional_fields["update_custom_composition"] = ""
            else:
                additional_fields["update_custom_composition"] = (
                    f"/frontend/anode/anodeUpdate/?id={row_obj.id}"
                )
        elif model_name == MODEL_TO_NAME_MAP[MaterialCharacterizationForm]:
            if row_obj.submitted or row_obj.is_deleted:
                additional_fields["update_material_form"] = ""
            else:
                additional_fields["update_material_form"] = (
                    f"/frontend/mc-form/?id={row_obj.id}"
                )
        elif model_name == MODEL_TO_NAME_MAP[Recovery]:
            results = row_obj.recovery_result.all()
            result_fields = RecoveryResult.update_form_get_request_fields()
            for field in result_fields["result"]:
                att_value = ""
                for result in results:
                    att_value += f"C{result.cycle_no} : {getattr(result, field)}\n"
                additional_fields[field] = att_value

        data[f"{row_obj.id}"] = additional_fields
    return data


def apply_table_filters(queryset, and_filters, model_fields, related_models):
    filtered_queryset = queryset
    for or_filters in and_filters:
        or_Q = Q()
        for or_filter in or_filters:
            field_name = or_filter["field_name"]
            filter_type = or_filter["filter_type"]
            filter_value = or_filter[
                "filter_value"
            ]  # for between_or_equal, expecting filter_value to be an array

            if field_name in model_fields.keys():
                if filter_type == "range":
                    if model_fields[field_name] in [
                        "IntegerField",
                        "DecimalField",
                        "FloatField",
                        "BigAutoField",
                    ]:
                        try:
                            or_Q |= create_query(
                                "range", "number", field_name, filter_value
                            )
                        except Exception as e:
                            print(str(e))
                            continue
                    elif model_fields[field_name] == "DateTimeField":
                        try:
                            or_Q |= create_query(
                                "range", "date", field_name, filter_value
                            )
                        except Exception as e:
                            print(str(e))
                            continue

                elif filter_type in ["gt", "gte", "lt", "lte"]:
                    if model_fields[field_name] in [
                        "IntegerField",
                        "DecimalField",
                        "FloatField",
                        "BigAutoField",
                    ]:
                        try:
                            value = float(filter_value)
                        except Exception as e:
                            print(str(e))
                            continue
                    elif model_fields[field_name] == "DateTimeField":
                        try:
                            date_obj = datetime.fromisoformat(
                                filter_value.replace("Z", "+05:30")
                            )
                            value = date_obj.date()
                        except Exception as e:
                            print(str(e))
                            continue
                    else:
                        continue
                    or_Q |= Q(**{f"{field_name}__{filter_type}": value})

                elif filter_type in ["icontains", "contains", "startswith", "endswith"]:
                    if model_fields[field_name] in ["CharField", "TextField"]:
                        filter_values = (
                            [v.strip() for v in str(filter_value).split(",")]
                            if isinstance(filter_value, str)
                            else [filter_value]
                        )
                        queries = Q()
                        for val in filter_values:
                            queries |= Q(**{f"{field_name}__{filter_type}": val})
                        or_Q &= queries
                        # or_Q &= Q(**{f'{field_name}__{filter_type}': filter_value})
                    # elif model_fields[field_name] == 'DateTimeField':
                    #     date = parser.parse(filter_value).astimezone(timezone.get_current_timezone()).date()
                    #     or_Q &= Q(**{f'{field_name}__{filter_type}': date})
                    elif model_fields[field_name] == "BooleanField":
                        or_Q |= Q(**{f"{field_name}": filter_value})
                    elif model_fields[field_name] in [
                        "ForeignKey",
                        "PrimaryKeyRelatedField",
                    ]:
                        if isinstance(filter_value, dict):
                            link_chain = [field_name]
                            sub_filter_type = ""
                            sub_filter_value = filter_value
                            while isinstance(sub_filter_value, dict):
                                link_chain.append(sub_filter_value["id"])
                                sub_filter_type = sub_filter_value["type"]
                                sub_filter_value = sub_filter_value["value"]

                            lookup_field = "__".join(link_chain)

                            if sub_filter_type == "datetime-local":
                                try:
                                    or_Q |= create_query(
                                        "range", "date", lookup_field, sub_filter_value
                                    )
                                except Exception as e:
                                    print(str(e))
                                    continue
                            elif sub_filter_type == "number":
                                try:
                                    or_Q |= create_query(
                                        "range",
                                        "number",
                                        lookup_field,
                                        sub_filter_value,
                                    )
                                except Exception as e:
                                    print(str(e))
                                    continue
                            elif sub_filter_type in ["select", "text"]:
                                if sub_filter_type == "select":
                                    or_Q &= Q(
                                        **{f"{lookup_field}__iexact": sub_filter_value}
                                    )
                                else:
                                    or_Q &= Q(
                                        **{
                                            f"{lookup_field}__icontains": sub_filter_value
                                        }
                                    )
                            else:
                                or_Q &= Q(
                                    **{f"{field_name}__icontains": sub_filter_value}
                                )
                        else:
                            related_field = related_models.get(
                                field_name, "name"
                            )  # Default to 'name'

                            if related_field == User:
                                search_field = "username"
                            elif hasattr(related_field, "default_model_search_field"):
                                search_field = (
                                    related_field.default_model_search_field()
                                )
                            else:
                                search_field = "unique_custom_id"
                            or_Q &= Q(
                                **{
                                    f"{field_name}__{search_field}__icontains": filter_value
                                }
                            )
                elif filter_type in ["multiselect"]:
                    if model_fields[field_name] in [
                        "BooleanField",
                        "ChoiceField",
                        "CharField",
                    ]:
                        for v in filter_value:  # filter_value is an array for this case
                            or_Q |= Q(**{f"{field_name}": v})

                elif filter_type in ["equal_to"]:
                    or_Q |= Q(**{f"{field_name}": filter_value})
                else:
                    continue
        filtered_queryset = filtered_queryset.filter(or_Q)
    return filtered_queryset


def filter_queryset(queryset: QuerySet, filters: List, model: models.Model) -> QuerySet:
    try:
        model_fields = {}
        related_models = {}
        for field in model._meta.fields:
            model_fields[field.name] = field.get_internal_type()
            if field.get_internal_type() == "ForeignKey":
                related_models[field.name] = field.related_model
        and_filters = []
        for query in filters:
            field_name = query["id"]
            filter_type = (
                "range"
                if model_fields[field_name]
                in [
                    "IntegerField",
                    "BigAutoField",
                    "FloatField",
                    "DateTimeField",
                    "DecimalField",
                ]
                else (
                    "equal_to"
                    if model_fields[field_name] == "BooleanField"
                    else "icontains"
                )
            )
            and_filters.append(
                [
                    {
                        "field_name": field_name,
                        "filter_type": filter_type,
                        "filter_value": (
                            query["value"] == "true"
                            if model_fields[field_name] == "BooleanField"
                            else query["value"]
                        ),
                    }
                ]
            )
        return apply_table_filters(queryset, and_filters, model_fields, related_models)
    except Exception as e:
        print(str(e))
        return queryset


def generate_custom_unique_id(model: type(models.Model), INITIAL_OFFSET: int) -> str:
    last_object = model.objects.select_for_update().order_by("-id").first()
    if last_object and last_object.unique_custom_id:
        last_id = int(last_object.unique_custom_id.split("-")[-1])
        return f"{model.get_unique_custom_id_prefix()}-{last_id + 1}"
    else:
        return f"{model.get_unique_custom_id_prefix()}-{INITIAL_OFFSET}"


def get_chat_history(corresponding_chat_obj, bot_user_id):
    messages = Message.objects.filter(
        corresponding_chat=corresponding_chat_obj
    ).order_by("-timestamp")[:NUM_MESSAGES_ALUABOT_CONTEXT]
    context = []
    for message_obj in messages:
        context.append(
            {
                "sender": "bot" if message_obj.sender.id == bot_user_id else "user",
                "message": message_obj.message,
            }
        )
    return context


def process_question(
    corresponding_chat_obj: models.Model,
    question: str,
    user: models.Model,
    previous_message_obj: type(models.Model) = None,
) -> dict:
    try:
        alua_bot_user = get_object_or_404(User, username=ALUA_BOT_USERNAME)

        context = None
        if previous_message_obj is not None:
            context = get_chat_history(
                previous_message_obj.corresponding_chat, alua_bot_user.id
            )
        answer_resp = get_chatbot_answer(question, context)
        if not answer_resp["status"]:
            raise Exception(answer_resp["error"])

        result_text = answer_resp["data"]["resp"]["result"]
        question_message = Message.objects.create(
            corresponding_chat=corresponding_chat_obj,
            sender=user,
            message=question,
            previous_message=previous_message_obj,
        )
        question_message.save()

        answer_message = Message.objects.create(
            corresponding_chat=corresponding_chat_obj,
            sender=alua_bot_user,
            message=result_text,
            previous_message=question_message,
        )
        answer_message.save()

        source_document_obj = SourceDocument.objects.create(
            corresponding_message=answer_message,
            source_document_data=answer_resp["data"]["resp"]["source_documents"],
        )
        source_document_obj.save()

        return {
            "question_message_obj": question_message,
            "answer_message_obj": answer_message,
        }
    except Exception as e:
        print(f"Error in process_question: {str(e)}")
        raise Exception(e)


def get_users_from_usernames(usernames: list) -> list:
    users = []
    for username in usernames:
        user = get_object_or_404(User, username=username)
        if user:
            users.append(user)
    return users
