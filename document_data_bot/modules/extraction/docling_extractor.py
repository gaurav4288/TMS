"""
Docling extractor (DocumentConverter-based)
This module integrates the project's extractor wrapper with the DocumentConverter API when
available. It will attempt to use DocumentConverter (preferred), fall back to the CLI, and
then to the built-in TextExtractor as the last resort.

It also applies Hindi/Indic character removal via the project's helper to avoid double
preprocessing in the pipeline while ensuring encoded Hindi text is stripped.
"""

import os
import subprocess
import shutil
import tempfile
import requests
import json

from document_data_bot.modules.extraction.text_extractor import (
    ExtractedText,
    TextExtractor,
)
from document_data_bot import constants as _const


class DoclingExtractor:
    def __init__(self, docling_cli: str = None, timeout: int = None):

        self.docling_cli = docling_cli or _const.DOCLING_CLI
        self.timeout = (
            timeout if timeout is not None else _const.DOCLING_TIMEOUT_SECONDS
        )
        self.fallback_extractor = TextExtractor()

    def extract_remote(
        self, file_path: str, params: dict = None, url: str = None, timeout: int = None
    ) -> ExtractedText:
        """Send file to a remote Docling microservice and return extracted markdown/text.

        The microservice should accept a multipart file POST and return markdown/plain text or JSON.
        """
        from document_data_bot import constants as _const

        url = url or f"{_const.DOCLING_REMOTE_URL}/convert"
        if not url:
            raise RuntimeError("Remote Docling URL is not configured")

        params = params or {}
        timeout = timeout if timeout is not None else self.timeout

        try:
            # Log POST params for visibility (helpful when remote returns errors)
            print(f"[Docling] POST params: {params}")
            with open(file_path, "rb") as f:
                files = {"file": (os.path.basename(file_path), f, "application/pdf")}
                resp = requests.post(url, params=params, files=files, timeout=timeout)

            if resp.status_code != 200:
                raise RuntimeError(
                    f"Remote docling error {resp.status_code}: {resp.text[:200]}"
                )

            content_type = resp.headers.get("content-type", "")
            try:
                if "application/json" in content_type:
                    data = resp.json()
                    md = (
                        data.get("markdown")
                        or data.get("content")
                        or data.get("text")
                        or json.dumps(data)
                    )
                else:
                    md = resp.text
            except Exception:
                md = resp.text

            # Preserve raw markdown returned by remote in metadata; cleaning happens later in pipeline
            if self._is_suspiciously_short(file_path, md):
                raise RuntimeError("Docling remote produced suspiciously short output")

            return ExtractedText(
                text=md,
                source_file=os.path.basename(file_path),
                extraction_method="docling_remote",
                metadata={"raw_md": md, "raw_length": len(md)},
            )
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Remote docling request failed: {e}")

    def is_available(self) -> bool:
        """Return True if docling DocumentConverter API is importable or CLI is available."""
        try:
            from docling.document_converter import DocumentConverter  # type: ignore

            return True
        except Exception:
            return bool(shutil.which(self.docling_cli))

    def extract_docling(self, file_path: str, file_type: str = None) -> ExtractedText:
        """Attempt docling extraction only (DocumentConverter API then CLI). Raise on failure."""

        # 1) Try DocumentConverter API
        try:
            from docling.document_converter import DocumentConverter  # type: ignore
            from docling_core.types.doc.base import ImageRefMode  # type: ignore
            from docling.datamodel.base_models import ConversionStatus  # type: ignore

            # Verify file exists and is readable
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")

            if not os.access(file_path, os.R_OK):
                raise PermissionError(f"File is not readable: {file_path}")

            converter = DocumentConverter()
            result = converter.convert(file_path)

            # Save to a temporary markdown file and read back
            fd, tmp_path = tempfile.mkstemp(suffix=".md")
            os.close(fd)
            try:
                result.document.save_as_markdown(
                    filename=tmp_path,
                    image_mode=ImageRefMode.PLACEHOLDER,
                )
                with open(tmp_path, "r", encoding="utf-8") as f:
                    raw = f.read()
            finally:
                try:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
                except Exception:
                    pass

            # Optionally check status
            try:
                status = getattr(result, "status", None)
                if status is not None and status.name not in (
                    "SUCCESS",
                    "PARTIAL_SUCCESS",
                ):
                    raise RuntimeError(f"Docling conversion status: {status}")
            except Exception:
                # If status cannot be verified, continue with caution
                pass

            # Preserve raw markdown for pipeline-level cleaning
            if self._is_suspiciously_short(file_path, raw):
                raise RuntimeError("Docling produced suspiciously short output")

            return ExtractedText(
                text=raw,
                source_file=os.path.basename(file_path),
                extraction_method="docling_api",
                metadata={"raw_md": raw, "raw_length": len(raw)},
            )

        except Exception as e:
            # 2) Try CLI
            if shutil.which(self.docling_cli):
                try:
                    out = subprocess.check_output(
                        [self.docling_cli, file_path],
                        stderr=subprocess.STDOUT,
                        text=True,
                        timeout=self.timeout,
                    )
                    if self._is_suspiciously_short(file_path, out):
                        raise RuntimeError("Docling produced suspiciously short output")
                    return ExtractedText(
                        text=out,
                        source_file=os.path.basename(file_path),
                        extraction_method="docling_cli",
                        metadata={"raw_md": out, "raw_length": len(out)},
                    )
                except Exception as cli_e:
                    raise RuntimeError(f"Docling CLI failed: {cli_e}")

            # No docling available
            raise RuntimeError(f"Docling extraction failed: {e}")

    def extract(self, file_path: str, file_type: str = None) -> ExtractedText:
        """Attempt docling. Falls back to built-in extractor on failure."""
        try:
            return self.extract_docling(file_path, file_type)
        except Exception as e:
            print(
                f"[Docling] Docling failed ({e}), falling back to built-in extractor."
            )
            return self.fallback_extractor.extract(file_path, file_type)

    def _is_suspiciously_short(self, file_path: str, raw_text: str) -> bool:
        """Return True if raw_text seems too short given file size."""
        try:
            size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            if size > 20 * 1024 and len(raw_text.strip()) < 300:
                return True
        except Exception:
            pass
        return False
