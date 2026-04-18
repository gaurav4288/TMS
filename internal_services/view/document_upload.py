# internal_services/document_local.py
import mimetypes
import os
import uuid
from datetime import datetime
from typing import Optional

from django.conf import settings
from django.http import HttpResponse, FileResponse
from django.utils import timezone
from rest_framework.response import Response
from rest_framework import status

from internal_services.constants import MAX_IMAGE_SIZE_UPLOAD_S3
from internal_services.helper import views_utils  # keep your resize util if present


# Base directory for documents (configure in settings.py)
BASE_DOCUMENT_PATH = getattr(settings, "INTERNAL_DOCUMENTS_ROOT", None)
if not BASE_DOCUMENT_PATH:
    BASE_DOCUMENT_PATH = os.path.join(getattr(settings, "MEDIA_ROOT", "."), "documents")


def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)


def normalize_field_name(name: str) -> str:
    """
    Normalize a dynamic field name into a URL-safe / filesystem-safe token:
      fields[2].value -> fields_2_value
    Removes spaces and converts '.' to '_' as well.
    """
    if not isinstance(name, str):
        return str(name)
    safe = name.replace("[", "_").replace("]", "").replace(".", "_").replace(" ", "_")
    return safe


def is_safe_filename(name: str) -> bool:
    """
    Very small blocklist for file names to prevent directory traversal / absolute paths.
    """
    if not isinstance(name, str):
        return False
    if ".." in name or name.startswith("/") or "\\" in name:
        return False
    # you can add more checks (null bytes, control chars) if needed
    return True


def _make_encoded_name(original_name: str, uploading_user: str) -> str:
    uploading_time = timezone.make_aware(
        datetime.now(), timezone.get_current_timezone()
    ).strftime("%Y%m%d%H%M%S")
    return (
        f"{uploading_user}_{uploading_time}_{str(uuid.uuid4())[:16]}--{original_name}"
    )


def _safe_paths_for_field(app_name: str, field_name: str, key: str) -> list:
    """
    Return list of possible directory paths to try, preferring normalized.
    This enables backward compatibility (old uploads with raw field_name).
    """
    safe = normalize_field_name(field_name)
    paths = [
        os.path.join(BASE_DOCUMENT_PATH, app_name, safe, str(key)),
        os.path.join(BASE_DOCUMENT_PATH, app_name, field_name, str(key)),
    ]
    # remove duplicates but keep order
    seen = set()
    out = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            out.append(p)
    return out


def upload_document_helper(document, app_name, field_name, key, uploading_user):
    """
    Save uploaded `document` to local filesystem in:
      BASE_DOCUMENT_PATH / app_name / safe_field_name / key / encoded_name
    Returns: {status: True, details: {...}} on success or {"error": str} on failure.
    """
    # Basic presence checks
    if not all([document, app_name, field_name, key]):
        return {"error": "Missing document or app_name or field_name or key"}

    # Determine original filename (Django UploadedFile provides `name`)
    original_name = (
        getattr(document, "name", getattr(document, "_name", None)) or "file"
    )
    if len(original_name) > 200:
        return {"error": "Document name cannot be more than 200 characters"}

    # Optional: resize images if too large (keeps previous behavior)
    ext = original_name.split(".")[-1].lower()
    if (
        ext in ["png", "jpg", "jpeg", "bmp"]
        and getattr(document, "size", 0) > MAX_IMAGE_SIZE_UPLOAD_S3
    ):
        document = views_utils.resize_image_to_max_size_avl(
            MAX_IMAGE_SIZE_UPLOAD_S3, document
        )

    # Use normalized folder for new uploads
    safe_field_name = normalize_field_name(field_name)
    document_dir = os.path.join(BASE_DOCUMENT_PATH, app_name, safe_field_name, str(key))
    ensure_dir(document_dir)

    encoded_name = _make_encoded_name(original_name, uploading_user)
    file_path = os.path.join(document_dir, encoded_name)

    # Write file to disk (streaming chunks)
    try:
        with open(file_path, "wb+") as f:
            for chunk in document.chunks():
                f.write(chunk)
    except Exception as e:
        return {"error": f"Failed writing file: {str(e)}"}

    # Construct URL matching your urls.py ordering:
    # /internal_services/get_documents_from_local/<app_name>/<field_name>/<key>/<filename>
    document_url = f"/internal_services/get_documents_from_local/{app_name}/{safe_field_name}/{key}/{encoded_name}"

    return {
        "status": True,
        "details": {
            "document_name": original_name,
            "document_encoded_name": encoded_name,
            "document_url": document_url,
        },
    }


def upload_documents_local(request, app_name, field_name, key):
    """
    POST endpoint helper: accepts files under 'uploaded_files' and returns list of details
    """
    try:
        documents = request.FILES.getlist("uploaded_files")
        uploading_user = (
            request.user.username.replace(".", "")
            if getattr(request, "user", None)
            else "anon"
        )
        result = []

        for document in documents:
            resp = upload_document_helper(
                document, app_name, field_name, key, uploading_user
            )
            if resp.get("status"):
                result.append(resp["details"])
            else:
                return Response(
                    {"status": False, "error": resp.get("error")},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

        return Response(result, status=status.HTTP_200_OK)
    except Exception as e:
        return Response(
            {"status": False, "error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


def _find_existing_file_path(
    app_name: str, field_name: str, key: str, document_name_uploaded: str
) -> Optional[str]:
    """
    Try normalized path first, then raw path (backwards compatibility).
    Returns an absolute file path if found, otherwise None.
    """
    for base in _safe_paths_for_field(app_name, field_name, key):
        candidate = os.path.join(base, document_name_uploaded)
        if os.path.exists(candidate):
            return candidate
    return None


def delete_documents_local(app_name, field_name, key, document_name_uploaded):
    """
    Delete a file. Field_name in URL may be normalized or raw; we try normalized first,
    then fallback to raw folder to preserve older uploads.
    """
    try:
        if not is_safe_filename(document_name_uploaded):
            return Response(
                {"error": "Invalid file name"}, status=status.HTTP_400_BAD_REQUEST
            )

        found = _find_existing_file_path(
            app_name, field_name, key, document_name_uploaded
        )
        if not found:
            return Response(
                {"error": "File not found"}, status=status.HTTP_404_NOT_FOUND
            )

        os.remove(found)
        return Response({"status": True})
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def get_documents_local(app_name, field_name, key, document_name_uploaded):
    """
    Serve the file bytes to the client. Use _find_existing_file_path to support older raw folders.
    """
    try:
        if not is_safe_filename(document_name_uploaded):
            return Response(
                {"error": "Invalid file name"}, status=status.HTTP_400_BAD_REQUEST
            )

        found = _find_existing_file_path(
            app_name, field_name, key, document_name_uploaded
        )
        if not found:
            return Response(
                {"error": "File not found"}, status=status.HTTP_404_NOT_FOUND
            )

        content_type, _ = mimetypes.guess_type(found)
        content_type = content_type or "application/octet-stream"

        # Use FileResponse for efficient streaming; add Content-Disposition with original filename hint
        original_hint = (
            document_name_uploaded.split("--", 1)[-1]
            if "--" in document_name_uploaded
            else document_name_uploaded
        )
        response = FileResponse(open(found, "rb"), content_type=content_type)
        response["Content-Disposition"] = f'inline; filename="{original_hint}"'
        return response
    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
