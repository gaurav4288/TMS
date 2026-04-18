"""
File Handler Module
Handles file operations for document processing
"""

import hashlib
from typing import Optional
from pathlib import Path


class FileHandler:
    """Utility class for file operations"""

    def __init__(self, base_dir: str = "media/documents"):
        """
        Initialize file handler

        Args:
            base_dir: Base directory for document storage
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def save_file(
        self, file_data: bytes, filename: str, subfolder: Optional[str] = None
    ) -> str:
        """
        Save file to disk

        Args:
            file_data: File binary data
            filename: Original filename
            subfolder: Optional subfolder name

        Returns:
            Path to saved file
        """
        if subfolder:
            save_dir = self.base_dir / subfolder
            save_dir.mkdir(parents=True, exist_ok=True)
        else:
            save_dir = self.base_dir

        filepath = save_dir / filename

        with open(filepath, "wb") as f:
            f.write(file_data)

        return str(filepath)

    def get_file_hash(self, filepath: str) -> str:
        """
        Calculate MD5 hash of file

        Args:
            filepath: Path to file

        Returns:
            MD5 hash string
        """
        hash_md5 = hashlib.md5()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def file_exists(self, filepath: str) -> bool:
        """Check if file exists"""
        return Path(filepath).exists()

    def get_file_size(self, filepath: str) -> int:
        """Get file size in bytes"""
        return Path(filepath).stat().st_size

    def delete_file(self, filepath: str) -> bool:
        """
        Delete file from disk

        Args:
            filepath: Path to file

        Returns:
            True if successful, False otherwise
        """
        try:
            Path(filepath).unlink()
            return True
        except Exception as e:
            print(f"  ✗ Failed to delete file: {e}")
            return False
