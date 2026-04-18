"""
Document Ingestion Layer
Handles multi-file upload and merging
"""

import os
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class DocumentInput:
    """Represents a single document input"""

    file_path: str
    file_name: str
    file_type: str  # pdf, docx, image, url
    content: Optional[bytes] = None

    def __post_init__(self):
        if not self.file_type:
            self.file_type = self._detect_file_type()

    def _detect_file_type(self) -> str:
        """Auto-detect file type from extension"""
        ext = self.file_name.lower().split(".")[-1]
        type_mapping = {
            "pdf": "pdf",
            "doc": "docx",
            "docx": "docx",
            "png": "image",
            "jpg": "image",
            "jpeg": "image",
            "tiff": "image",
            "tif": "image",
        }
        return type_mapping.get(ext, "unknown")


class DocumentIngestion:
    """
    Multi-file document ingestion system
    Accepts PDFs, images, DOCX files and URLs
    """

    def __init__(self):
        self.supported_extensions = [
            ".pdf",
            ".doc",
            ".docx",
            ".png",
            ".jpg",
            ".jpeg",
            ".tiff",
            ".tif",
        ]

    def ingest_files(self, file_paths: List[str]) -> List[DocumentInput]:
        """
        Ingest multiple files at once

        Args:
            file_paths: List of file paths to ingest

        Returns:
            List of DocumentInput objects
        """
        documents = []

        for file_path in file_paths:
            if not os.path.exists(file_path):
                print(f"⚠️  File not found: {file_path}")
                continue

            file_name = os.path.basename(file_path)
            ext = os.path.splitext(file_name)[1].lower()

            if ext not in self.supported_extensions:
                print(f"⚠️  Unsupported file type: {file_name}")
                continue

            try:
                with open(file_path, "rb") as f:
                    content = f.read()

                doc = DocumentInput(
                    file_path=file_path,
                    file_name=file_name,
                    file_type=self._map_extension_to_type(ext),
                    content=content,
                )
                documents.append(doc)
                print(f"✓ Ingested: {file_name} ({len(content)} bytes)")

            except Exception as e:
                print(f"✗ Failed to ingest {file_name}: {e}")

        return documents

    def ingest_folder(
        self, folder_path: str, recursive: bool = True
    ) -> List[DocumentInput]:
        """
        Ingest all supported documents from a folder

        Args:
            folder_path: Path to folder
            recursive: Whether to search subdirectories

        Returns:
            List of DocumentInput objects
        """
        file_paths = []

        if recursive:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    if any(
                        file.lower().endswith(ext) for ext in self.supported_extensions
                    ):
                        file_paths.append(os.path.join(root, file))
        else:
            if os.path.isdir(folder_path):
                for file in os.listdir(folder_path):
                    file_path = os.path.join(folder_path, file)
                    if os.path.isfile(file_path) and any(
                        file.lower().endswith(ext) for ext in self.supported_extensions
                    ):
                        file_paths.append(file_path)

        print(f"📂 Found {len(file_paths)} documents in {folder_path}")
        return self.ingest_files(file_paths)

    def merge_documents(self, documents: List[DocumentInput]) -> Dict:
        """
        Merge metadata from multiple documents
        Useful when tender spans multiple files

        Returns:
            Dictionary with merged metadata
        """
        return {
            "total_files": len(documents),
            "file_names": [doc.file_name for doc in documents],
            "file_types": list(set(doc.file_type for doc in documents)),
            "total_size": sum(
                len(doc.content) if doc.content else 0 for doc in documents
            ),
        }

    def _map_extension_to_type(self, ext: str) -> str:
        """Map file extension to document type"""
        mapping = {
            ".pdf": "pdf",
            ".doc": "docx",
            ".docx": "docx",
            ".png": "image",
            ".jpg": "image",
            ".jpeg": "image",
            ".tiff": "image",
            ".tif": "image",
        }
        return mapping.get(ext.lower(), "unknown")

    @staticmethod
    def validate_document(doc: DocumentInput) -> tuple[bool, str]:
        """
        Validate document before processing

        Returns:
            (is_valid, error_message)
        """
        # Check file exists
        if not os.path.exists(doc.file_path):
            return False, "File does not exist"

        # Check file size (max 50MB)
        file_size = os.path.getsize(doc.file_path)
        if file_size > 50 * 1024 * 1024:  # 50MB
            return False, f"File too large: {file_size / (1024*1024):.2f}MB (max 50MB)"

        # Check file is readable
        if not os.access(doc.file_path, os.R_OK):
            return False, "File is not readable"

        return True, ""
