import os
import time
import hashlib
import requests
from typing import Optional, Set
from urllib.parse import urlparse, parse_qs

from document_data_bot import constants

# Assuming this comes from your local project structure
from document_data_bot.modules.extraction.text_extractor import TextExtractor


# --------------------------------------------------
# STABLE DOC ID
# --------------------------------------------------


def create_doc_id(url: str = None, file_path: str = None) -> str:
    """Generates a stable 16-char ID based on URL or Path."""
    src = (url or file_path or str(time.time())).encode("utf-8")
    return hashlib.md5(src).hexdigest()[:16]


class RecursiveProcessor:
    """
    STRICT Recursive Processor with memory and resource management
    - Extracts full text from the Root document.
    - Extracts 12000 chars from linked .pdf/.docx files.
    - Limits depth, total document count, and total text size.
    - Tracks and cleans up downloaded files.
    """

    def __init__(self, max_depth: int = None, max_docs: int = 30, max_text_size: int = 50 * 1024 * 1024):
        self.max_depth = (
            max_depth if max_depth is not None else constants.MAX_RECURSION_DEPTH
        )
        self.max_docs = max_docs
        self.max_text_size = max_text_size  # 50MB default
        self.text_extractor = TextExtractor()
        # Import DoclingExtractor lazily to avoid circular imports during test collection
        from document_data_bot.modules.extraction.docling_extractor import (
            DoclingExtractor,
        )

        self.docling_extractor = DoclingExtractor()

        self.processed_ids: Set[str] = set()
        self.collected_text: list[str] = []
        self.downloaded_files: list[str] = []
        self.total_text_size: int = 0

        from document_data_bot import constants as _const

        self.download_dir = _const.DOWNLOAD_DIR
        os.makedirs(self.download_dir, exist_ok=True)

    # --------------------------------------------------
    # FILE DOWNLOADER
    # --------------------------------------------------

    def download_file_raw(self, url: str) -> Optional[str]:
        """Downloads a file with size validation and returns the local path if it's a valid PDF/DOCX."""
        print(f"[Stage] → Downloading: {url}")

        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
            }

            r = requests.get(url, headers=headers, timeout=30, stream=True, verify=True)
            r.raise_for_status()

            # Check download size limit during streaming
            total_downloaded = 0
            MAX_DOWNLOAD_SIZE = 50 * 1024 * 1024  # 50MB limit

            # 1. Determine Extension
            ext = None
            url_lower = url.lower()

            if ".pdf" in url_lower:
                ext = ".pdf"
            elif ".docx" in url_lower:
                ext = ".docx"
            else:
                # Fallback: Check Query Params
                parsed = urlparse(url)
                qs = parse_qs(parsed.query)
                for v in qs.values():
                    for item in v:
                        if item.lower().endswith(".docx"):
                            ext = ".docx"
                        elif item.lower().endswith(".pdf"):
                            ext = ".pdf"

            if not ext:
                print(f"[Stage] ⚠️ Unknown file type for {url}, skipping.")
                return None

            # 2. Save File
            doc_id = create_doc_id(url=url)
            filename = f"dl_{doc_id}{ext}"
            file_path = os.path.join(self.download_dir, filename)

            with open(file_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=8192):
                    total_downloaded += len(chunk)
                    # Terminate early if file exceeds size limit
                    if total_downloaded > MAX_DOWNLOAD_SIZE:
                        f.close()
                        os.remove(file_path)
                        print(f"[Stage] ✗ File exceeds {MAX_DOWNLOAD_SIZE / 1024 / 1024:.0f}MB limit: {url}")
                        return None
                    f.write(chunk)

            # Track downloaded file for cleanup
            self.downloaded_files.append(file_path)
            return file_path

        except Exception as e:
            print(f"[Stage] ❌ Download failed: {e}")
            return None

    # --------------------------------------------------
    # ENTRY POINT
    # --------------------------------------------------

    def process(self, file_path: str, root_text: Optional[str] = None) -> dict:
        """Starts the recursive processing from a local root file.

        Args:
            file_path: Path to the root PDF/DOCX file
            root_text: Pre-extracted text from root file (avoids duplicate extraction)
        """
        # Reset state for fresh run
        self.collected_text = []
        self.processed_ids = {create_doc_id(file_path=file_path)}
        self.downloaded_files = []
        self.total_text_size = 0

        try:
            self._process_file(file_path, depth=0, is_root=True, root_text=root_text)
        finally:
            # Always cleanup downloaded files on exit
            self._cleanup()

        return {
            "merged_text": "\n".join(self.collected_text),
            "doc_count": len(self.processed_ids),
        }

    # --------------------------------------------------
    # INTERNAL RECURSION
    # --------------------------------------------------

    def _process_file(
        self, file_path: str, depth: int, is_root: bool, root_text: Optional[str] = None
    ):
        if depth > self.max_depth or not os.path.exists(file_path):
            return

        print(f"[Stage] Extracting text (Depth {depth}): {file_path}")

        try:
            # Use pre-extracted root_text if provided (avoids duplicate extraction)
            if is_root and root_text:
                print(f"[Stage] ✓ Using pre-extracted root text (skipping extraction)")
                extracted_text = root_text
            else:
                # Use Docling for extraction
                extracted = self.docling_extractor.extract_docling(file_path, None)
                if not extracted or not extracted.text.strip():
                    return
                extracted_text = extracted.text

            # 1. Store Text
            doc_name = os.path.basename(file_path)
            if is_root:
                # Root document: --main--
                self.collected_text.append(f"\n--main--\n{extracted_text}")
                self.total_text_size += len(extracted_text)
            else:
                # Linked documents: extract 12000 chars and label as --doc1--, --doc2--, etc.
                snippet = extracted_text[:12000]
                # Check size limit before adding
                if self.total_text_size + len(snippet) > self.max_text_size:
                    print(f"[Stage] 🛑 Text size limit ({self.max_text_size / 1024 / 1024:.0f}MB) reached, stopping recursion.")
                    return
                doc_count = len(
                    [t for t in self.collected_text if t.strip().startswith("--doc")]
                )
                self.collected_text.append(f"\n--doc{doc_count + 1}--\n{snippet}")
                self.total_text_size += len(snippet)

            # 2. Extract Links and Recurse (Only if below max depth and file is PDF)
            if depth < self.max_depth and file_path.lower().endswith(".pdf"):
                links = self.text_extractor.extract_links_from_pdf(file_path)

                for link in links:
                    url = link[0] if isinstance(link, tuple) else link
                    if not isinstance(url, str) or not url.startswith("http"):
                        continue

                    # FILTER: Only process .pdf or .docx links
                    url_lower = url.lower()
                    if not (".pdf" in url_lower or ".docx" in url_lower):
                        print(f"[Stage] ⊘ Skipping non-document link: {url}")
                        continue

                    doc_id = create_doc_id(url=url)
                    if doc_id in self.processed_ids:
                        continue

                    if len(self.processed_ids) >= self.max_docs:
                        print("[Stage] 🛑 Max docs reached.")
                        break

                    self.processed_ids.add(doc_id)

                    # Download and Recurse
                    downloaded_path = self.download_file_raw(url)
                    if downloaded_path:
                        self._process_file(downloaded_path, depth + 1, is_root=False)

        except Exception as e:
            print(f"[Stage] ❌ Error processing {file_path}: {e}")

    def _cleanup(self):
        """Remove all downloaded files (but not the source directory itself)"""
        for file_path in self.downloaded_files:
            # Safety check: do not delete files outside DOWNLOAD_DIR
            if not file_path.startswith(self.download_dir):
                print(f"[Stage] ⚠️ Skipping cleanup of file outside download dir: {file_path}")
                continue
            
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    print(f"[Stage] 🗑️ Removed temp file: {file_path}")
                except Exception as e:
                    print(f"[Stage] ⚠️ Could not remove {file_path}: {e}")
        
        self.downloaded_files.clear()


# --------------------------------------------------
# PUBLIC HELPER
# --------------------------------------------------


def process_tender_with_recursion(file_path: str):
    return RecursiveProcessor().process(file_path)
