"""
ZIP validation and safe extraction utilities with nested ZIP support.
"""

from __future__ import annotations

import os
import re
import shutil
import zipfile
import tempfile
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Set


INVALID_FILENAME_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')

DEFAULT_MAX_ENTRIES = 2000
DEFAULT_MAX_MEMBER_SIZE = 100 * 1024 * 1024  # 100 MB per file
DEFAULT_MAX_UNCOMPRESSED_SIZE = 500 * 1024 * 1024  # 500 MB total
DEFAULT_MAX_COMPRESSION_RATIO = 100.0

# Target file extensions for extraction
TARGET_EXTENSIONS: Set[str] = {".pdf", ".docx", ".xlsx", ".xls", ".xlsm", ".doc"}


def sanitize_storage_name(
    name: str, max_length: int = 180, fallback: str = "file"
) -> str:
    """Sanitize a file/folder name for safe local storage."""
    cleaned = INVALID_FILENAME_CHARS_RE.sub("_", (name or "").strip())
    cleaned = re.sub(r"\s+", "_", cleaned).strip("._")
    if not cleaned:
        cleaned = fallback
    return cleaned[:max_length]


def _normalize_member_path(member_name: str) -> PurePosixPath:
    normalized = (member_name or "").replace("\\", "/")
    pure = PurePosixPath(normalized)

    if not pure.parts:
        raise ValueError("Empty ZIP entry path.")
    if pure.is_absolute():
        raise ValueError(f"Absolute ZIP entry path is not allowed: {member_name}")
    if any(part in {".", "..", ""} for part in pure.parts):
        raise ValueError(f"Unsafe ZIP entry path: {member_name}")
    if ":" in pure.parts[0]:
        raise ValueError(f"Drive-style ZIP entry path is not allowed: {member_name}")

    return pure


def is_zip_file(filepath: str) -> bool:
    """Check if a file is a valid ZIP archive."""
    try:
        return zipfile.is_zipfile(filepath)
    except (OSError, IOError):
        return False


def validate_zip_archive(
    zip_path: str,
    *,
    max_entries: int = DEFAULT_MAX_ENTRIES,
    max_member_size: int = DEFAULT_MAX_MEMBER_SIZE,
    max_uncompressed_size: int = DEFAULT_MAX_UNCOMPRESSED_SIZE,
    max_compression_ratio: float = DEFAULT_MAX_COMPRESSION_RATIO,
) -> Dict[str, object]:
    """
    Validate ZIP file against corruption/encryption/zip-bomb/path-traversal checks.
    Returns metadata including validated member list.
    """
    if not zipfile.is_zipfile(zip_path):
        raise ValueError("Uploaded file is not a valid ZIP archive.")

    with zipfile.ZipFile(zip_path, "r") as archive:
        infos = [info for info in archive.infolist() if not info.is_dir()]
        if not infos:
            raise ValueError("ZIP archive does not contain any files.")

        if len(infos) > max_entries:
            raise ValueError(
                f"ZIP archive contains too many files ({len(infos)} > {max_entries})."
            )

        total_uncompressed_size = 0
        for info in infos:
            _normalize_member_path(info.filename)

            if info.flag_bits & 0x1:
                raise ValueError("Password-protected ZIP archives are not supported.")

            if info.file_size > max_member_size:
                raise ValueError(
                    f"ZIP entry '{info.filename}' exceeds per-file size limit."
                )

            total_uncompressed_size += info.file_size

            if info.compress_size == 0 and info.file_size > 0:
                raise ValueError(
                    f"ZIP entry '{info.filename}' has invalid compression metadata."
                )

            if info.compress_size > 0:
                ratio = info.file_size / info.compress_size
                if ratio > max_compression_ratio:
                    raise ValueError(
                        f"ZIP entry '{info.filename}' has suspicious compression ratio ({ratio:.2f})."
                    )

        if total_uncompressed_size > max_uncompressed_size:
            raise ValueError(
                f"ZIP archive expanded size exceeds limit ({total_uncompressed_size} bytes)."
            )

        bad_entry = archive.testzip()
        if bad_entry:
            raise ValueError(f"Corrupted ZIP entry found: {bad_entry}")

        return {
            "members": infos,
            "total_uncompressed_size": total_uncompressed_size,
            "entry_count": len(infos),
        }


def extract_nested_zip_archive(
    zip_path: str,
    destination_dir: str,
    *,
    target_extensions: Optional[Set[str]] = None,
    max_depth: int = 10,
    current_depth: int = 0,
    archive_prefix: str = "",
    _temp_dirs: Optional[List[str]] = None,
) -> List[Dict[str, object]]:
    """
    Recursively extract ZIP files and target documents from nested archives.

    Args:
        zip_path: Path to the ZIP file to extract
        destination_dir: Directory to extract files to
        target_extensions: Set of file extensions to extract (default: PDF, DOCX, Excel)
        max_depth: Maximum recursion depth for nested ZIPs
        current_depth: Current recursion depth (used internally)
        _temp_dirs: List to track temporary directories for cleanup (used internally)

    Returns:
        List of extracted file metadata dictionaries
    """
    if _temp_dirs is None:
        _temp_dirs = []

    if current_depth > max_depth:
        raise ValueError(f"Maximum nested ZIP depth ({max_depth}) exceeded.")

    # Use default target extensions if not specified
    extensions = (
        target_extensions if target_extensions is not None else TARGET_EXTENSIONS
    )
    allowed = {ext.lower() for ext in extensions}

    extracted_files: List[Dict[str, object]] = []

    # Validate and get members
    validation = validate_zip_archive(zip_path)
    members = validation["members"]

    # Create temporary directory for this extraction level
    temp_dir = tempfile.mkdtemp(prefix=f"zip_extract_depth_{current_depth}_")
    _temp_dirs.append(temp_dir)

    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            for info in members:
                member_path = _normalize_member_path(info.filename)
                original_name = member_path.name
                ext = Path(original_name).suffix.lower()

                # Extract to temp first to check if it's a ZIP
                temp_output = Path(temp_dir) / sanitize_storage_name(
                    original_name, fallback="file"
                )

                with archive.open(info, "r") as src, open(temp_output, "wb") as dst:
                    shutil.copyfileobj(src, dst, length=1024 * 1024)

                # Recurse only for actual ZIP entries.
                # OOXML files (.docx/.xlsx/.xlsm) are zip containers too, but should be
                # stored as files, not unpacked.
                is_nested_zip = ext == ".zip" and is_zip_file(str(temp_output))
                if is_nested_zip:
                    nested_archive_prefix = (
                        f"{archive_prefix}{str(member_path).replace('\\', '/')}/"
                    )
                    # Recursively extract nested ZIP
                    nested_files = extract_nested_zip_archive(
                        str(temp_output),
                        destination_dir,
                        target_extensions=extensions,
                        max_depth=max_depth,
                        current_depth=current_depth + 1,
                        archive_prefix=nested_archive_prefix,
                        _temp_dirs=_temp_dirs,
                    )
                    extracted_files.extend(nested_files)
                elif not allowed or ext in allowed:
                    # This is a target file - copy to destination
                    safe_name = sanitize_storage_name(
                        original_name, max_length=220, fallback="document"
                    )

                    # Create unique filename if collision exists
                    dest_path = Path(destination_dir) / safe_name
                    counter = 1
                    base_name = dest_path.stem
                    while dest_path.exists():
                        dest_path = (
                            Path(destination_dir) / f"{base_name}_{counter}{ext}"
                        )
                        counter += 1

                    os.makedirs(destination_dir, exist_ok=True)
                    shutil.copy2(temp_output, dest_path)

                    archive_relative_path = (
                        f"{archive_prefix}{str(member_path).replace('\\', '/')}"
                    )

                    extracted_files.append(
                        {
                            "archive_name": archive_relative_path,
                            "original_name": original_name,
                            "safe_name": dest_path.name,
                            "safe_relative_path": archive_relative_path,
                            "extracted_path": str(dest_path),
                            "file_size": info.file_size,
                            "extension": ext,
                            "depth": current_depth,
                        }
                    )

    finally:
        # Clean up temp directory for this level
        if temp_dir in _temp_dirs:
            shutil.rmtree(temp_dir, ignore_errors=True)
            _temp_dirs.remove(temp_dir)

    return extracted_files


def extract_zip_archive(
    zip_path: str,
    destination_dir: str,
    *,
    allowed_extensions: Optional[Set[str]] = None,
    flatten: bool = False,
    recursive: bool = False,
    max_depth: int = 10,
) -> List[Dict[str, object]]:
    """
    Safely extract ZIP file to destination directory.

    Args:
        zip_path: Path to the ZIP file
        destination_dir: Directory to extract files to
        allowed_extensions: Set of allowed file extensions (None = all)
        flatten: If True, flatten directory structure
        recursive: If True, recursively extract nested ZIP files
        max_depth: Maximum recursion depth for nested ZIPs

    Returns:
        List of extracted file metadata dictionaries
    """
    os.makedirs(destination_dir, exist_ok=True)

    if recursive:
        # Use the recursive extraction function
        extensions = (
            allowed_extensions if allowed_extensions is not None else TARGET_EXTENSIONS
        )
        return extract_nested_zip_archive(
            zip_path, destination_dir, target_extensions=extensions, max_depth=max_depth
        )

    # Original non-recursive extraction logic
    validation = validate_zip_archive(zip_path)
    members = validation["members"]
    allowed = {ext.lower() for ext in (allowed_extensions or set())}
    extracted_files: List[Dict[str, object]] = []

    with zipfile.ZipFile(zip_path, "r") as archive:
        for info in members:
            member_path = _normalize_member_path(info.filename)
            original_name = member_path.name
            ext = Path(original_name).suffix.lower()

            if allowed and ext not in allowed:
                continue

            if flatten:
                safe_name = sanitize_storage_name(
                    original_name, max_length=220, fallback="document"
                )
                relative_output = Path(safe_name)
            else:
                safe_parts = [
                    sanitize_storage_name(
                        part,
                        max_length=120 if idx < len(member_path.parts) - 1 else 220,
                        fallback="item" if idx < len(member_path.parts) - 1 else "file",
                    )
                    for idx, part in enumerate(member_path.parts)
                ]
                relative_output = Path(*safe_parts)

            output_path = Path(destination_dir) / relative_output
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with archive.open(info, "r") as src, open(output_path, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)

            extracted_files.append(
                {
                    "archive_name": str(member_path),
                    "original_name": original_name,
                    "safe_relative_path": str(relative_output).replace("\\", "/"),
                    "extracted_path": str(output_path),
                    "file_size": info.file_size,
                    "extension": ext,
                }
            )

    return extracted_files


# Convenience function for the specific use case
def extract_all_documents_from_zip(
    zip_path: str,
    destination_dir: str,
    *,
    max_depth: int = 10,
) -> List[Dict[str, object]]:
    """
    Extract all PDF, DOCX, and Excel files from a ZIP archive,
    including nested ZIP files.

    Args:
        zip_path: Path to the ZIP file
        destination_dir: Directory to extract files to
        max_depth: Maximum recursion depth for nested ZIPs

    Returns:
        List of extracted file metadata dictionaries
    """
    return extract_zip_archive(
        zip_path,
        destination_dir,
        allowed_extensions=TARGET_EXTENSIONS,
        recursive=True,
        max_depth=max_depth,
    )
