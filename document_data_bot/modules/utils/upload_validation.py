"""
File upload validation utilities
Validates file size, extension, and content before processing
"""

import hashlib
import os
from typing import Optional, Tuple
from django.core.files.uploadedfile import UploadedFile
import logging

logger = logging.getLogger(__name__)

# Configuration
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
ALLOWED_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt", ".zip"}
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "application/zip",
    "application/x-zip-compressed",
    "multipart/x-zip",
}


def calculate_file_hash(uploaded_file: UploadedFile) -> str:
    """Calculate SHA-256 hash of uploaded file for duplicate detection"""
    sha256_hash = hashlib.sha256()
    # Read file in chunks to handle large files
    uploaded_file.seek(0)
    for chunk in uploaded_file.chunks():
        sha256_hash.update(chunk)
    uploaded_file.seek(0)
    return sha256_hash.hexdigest()


def validate_file_upload(uploaded_file: UploadedFile) -> Tuple[bool, Optional[str]]:
    """
    Validate uploaded file against size, extension, and content constraints.

    Args:
        uploaded_file: Django UploadedFile object

    Returns:
        Tuple of (is_valid: bool, error_message: Optional[str])
    """
    if not uploaded_file:
        return False, "No file provided"

    # Check file size
    if uploaded_file.size == 0:
        return False, "Uploaded file is empty"

    if uploaded_file.size > MAX_FILE_SIZE:
        return (
            False,
            f"File size ({uploaded_file.size / 1024 / 1024:.1f}MB) exceeds {MAX_FILE_SIZE / 1024 / 1024:.0f}MB limit",
        )

    # Check file extension
    _, ext = os.path.splitext(uploaded_file.name)
    if ext.lower() not in ALLOWED_EXTENSIONS:
        return (
            False,
            f"File type '{ext}' not allowed. Accepted: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Check MIME type (if available)
    content_type = getattr(uploaded_file, "content_type", "") or ""
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        logger.warning(f"Unusual MIME type for {uploaded_file.name}: {content_type}")
        # Don't fail on MIME type mismatch, just warn

    return True, None


def get_or_create_duplicate_file_path(
    uploaded_file: UploadedFile, upload_dir: str = "tender_uploads"
) -> Tuple[str, bool]:
    """
    Check if file already exists (by hash), avoid duplicate processing.

    Returns:
        Tuple of (file_path, is_duplicate)
    """
    try:
        file_hash = calculate_file_hash(uploaded_file)
        # For now, just use the hash as a marker (actual de-dup check would query DB)
        logger.info(f"File hash: {file_hash[:8]}... for {uploaded_file.name}")
        # Would check here: if TenderSchema.objects.filter(file_hash=file_hash).exists()
        return file_hash, False
    except Exception as e:
        logger.error(f"Error calculating file hash: {e}")
        return "", False


def cleanup_temp_file(file_path: str):
    """Remove temporary uploaded file if processing fails"""
    try:
        if os.path.exists(file_path) and "temp_" in file_path:
            os.remove(file_path)
            logger.info(f"Cleaned up temp file: {file_path}")
    except Exception as e:
        logger.warning(f"Failed to cleanup temp file {file_path}: {e}")
