"""
Link Resolver & Crawler
Extracts URLs from documents, downloads linked PDFs/DOCs, and recursively processes them
"""

import os
import re
import time
import hashlib
import requests
from typing import List, Dict, Optional, Set
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin, parse_qs
from datetime import datetime


@dataclass
class LinkedDocument:
    """Represents a discovered linked document"""

    url: str
    source_tender_id: str
    document_type: str  # pdf, docx, html, excel, unknown
    downloaded_path: Optional[str] = None
    extraction_depth: int = 0
    status: str = "pending"  # pending, downloaded, processed, failed
    error_message: Optional[str] = None


class RateLimiter:
    """Simple token bucket rate limiter for domain-specific delays"""

    def __init__(self, requests_per_second: float = 2.0):
        self.requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        self.last_request_time = 0.0

    def wait(self):
        """Block until safe to make next request"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)
        self.last_request_time = time.time()


class LinkResolver:
    """
    Discovers and resolves links in tender documents
    Downloads referenced PDFs/DOCs with rate limiting, retry logic, and validation
    Supports recursive crawling with depth limit
    """

    # Constants
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
    ALLOWED_EXTENSIONS = {".pdf", ".docx", ".doc"}
    VALID_MIME_TYPES = {
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    MAX_RETRIES = 3
    RETRY_BACKOFF_FACTOR = 2.0  # Exponential backoff

    def __init__(
        self,
        download_dir: str = None,
        max_depth: int = None,
        max_links_per_level: int = None,
        timeout: int = None,
    ):
        # Use constants if not explicitly provided
        from document_data_bot import constants

        self.download_dir = (
            download_dir if download_dir is not None else constants.DOWNLOAD_DIR
        )
        self.max_depth = (
            max_depth if max_depth is not None else constants.MAX_RECURSION_DEPTH
        )
        self.max_links_per_level = (
            max_links_per_level
            if max_links_per_level is not None
            else constants.MAX_LINKS_PER_LEVEL
        )
        self.timeout = (
            timeout if timeout is not None else constants.RECURSION_TIMEOUT_SECONDS
        )

        self.downloaded_urls: Set[str] = set()
        self.failed_urls: Set[str] = set()
        self.rate_limiter = RateLimiter(requests_per_second=2.0)

        # Create download directory
        os.makedirs(self.download_dir, exist_ok=True)

    def _normalize_url(self, url: str) -> str:
        """Normalize URL for deduplication (sort query params, remove fragments)"""
        parsed = urlparse(url)
        # Sort query parameters
        if parsed.query:
            params = sorted(parse_qs(parsed.query, keep_blank_values=True).items())
            normalized_query = "&".join(
                f"{k}={v[0]}" for k, v in params if v
            )
        else:
            normalized_query = ""
        
        # Reconstruct without fragment
        normalized = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if normalized_query:
            normalized += f"?{normalized_query}"
        return normalized

    def _is_valid_content_type(self, content_type: Optional[str]) -> bool:
        """Verify MIME type is acceptable"""
        if not content_type:
            return False
        base_type = content_type.split(";")[0].strip().lower()
        return base_type in self.VALID_MIME_TYPES

    def extract_links(
        self, text: str, base_url: Optional[str] = None
    ) -> List[str]:
        """Extract all URLs from text with normalization and deduplication"""
        print("[Stage] Extracting links from text...")

        # Pattern for URLs
        url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        urls = re.findall(url_pattern, text)
        print(f"[Stage] Found {len(urls)} standard URLs.")

        # Also look for common tender portals
        portal_patterns = [
            r"gem\.gov\.in[/\w\-\.?=&]+",
            r"etenders\.gov\.in[/\w\-\.?=&]+",
            r"eprocure\.gov\.in[/\w\-\.?=&]+",
            r"tender[s]?\.gov\.in[/\w\-\.?=&]+",
        ]

        for pattern in portal_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            urls.extend([f"https://{match}" for match in matches])
        print(f"[Stage] Found {len(urls)} URLs after portal pattern matching.")

        # Resolve relative URLs if base_url provided
        if base_url:
            resolved_urls = []
            for url in urls:
                if not url.startswith(("http://", "https://")):
                    url = urljoin(base_url, url)
                resolved_urls.append(url)
            urls = resolved_urls
            print(f"[Stage] Resolved relative URLs using base_url: {base_url}")

        # Normalize and deduplicate
        unique_urls = set()
        for url in urls:
            normalized = self._normalize_url(url)
            unique_urls.add(normalized)

        return list(unique_urls)

    def _get_extension_from_content_type(
        self, content_type: Optional[str]
    ) -> str:
        """Get file extension from MIME type"""
        if not content_type:
            return ".pdf"  # Default to PDF

        mime_mapping = {
            "application/pdf": ".pdf",
            "application/msword": ".doc",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
            "application/vnd.ms-excel": ".xls",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
        }

        return mime_mapping.get(content_type.split(";")[0].strip(), ".pdf")

    def _get_document_type(self, url: str) -> str:
        """Determine document type from URL (single canonical definition)"""
        url_lower = url.lower()

        if url_lower.endswith(".pdf"):
            return "pdf"
        elif url_lower.endswith((".doc", ".docx")):
            return "docx"
        elif url_lower.endswith((".xls", ".xlsx")):
            return "excel"
        elif any(ext in url_lower for ext in [".html", ".htm", ".aspx", ".php"]):
            return "html"

        return "unknown"

    def _generate_filename(
        self, url: str, content_type: Optional[str] = None
    ) -> str:
        """Generate unique filename from URL and content type with timestamp + random suffix"""
        parsed_url = urlparse(url)

        # Try to get filename from URL path
        path_parts = parsed_url.path.split("/")
        filename = path_parts[-1] if path_parts else "document"

        # If no extension, add based on content type
        if "." not in filename:
            ext = self._get_extension_from_content_type(content_type)
            filename = f"{filename}{ext}"

        # Sanitize filename
        filename = re.sub(r'[<>:"/\\|?*]', "_", filename)

        # Add timestamp and random suffix to avoid collisions
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = hashlib.md5(url.encode()).hexdigest()[:4]
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{timestamp}_{random_suffix}{ext}"

        return filename

    def download_file_raw(self, url: str) -> Optional[str]:
        """Downloads a file with retries, size validation, and timeout handling"""
        if url in self.failed_urls:
            print(f"[Stage] ⚠️  Skipping previously failed URL: {url}")
            return None

        if url in self.downloaded_urls:
            print(f"[Stage] ⊘ Already downloaded: {url}")
            return None

        normalized_url = self._normalize_url(url)
        if normalized_url in self.downloaded_urls:
            print(f"[Stage] ⊘ URL already processed (normalized): {url}")
            return None

        print(f"[Stage] → Downloading: {url}")

        for attempt in range(self.MAX_RETRIES):
            try:
                self.rate_limiter.wait()

                headers = {
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
                }

                response = requests.get(
                    url, headers=headers, timeout=self.timeout, stream=True
                )
                response.raise_for_status()

                # Validate content type
                content_type = response.headers.get("content-type", "")
                if not self._is_valid_content_type(content_type):
                    print(
                        f"[Stage] ⚠️  Invalid content type: {content_type} for {url}"
                    )
                    self.failed_urls.add(normalized_url)
                    return None

                # Generate filename
                filename = self._generate_filename(url, content_type)
                file_path = os.path.join(self.download_dir, filename)

                # Stream download with size limit
                total_size = 0
                with open(file_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        total_size += len(chunk)
                        if total_size > self.MAX_FILE_SIZE:
                            f.close()
                            os.remove(file_path)
                            print(
                                f"[Stage] ✗ File exceeds {self.MAX_FILE_SIZE / 1024 / 1024:.0f}MB limit: {url}"
                            )
                            self.failed_urls.add(normalized_url)
                            return None
                        if chunk:
                            f.write(chunk)

                file_size = os.path.getsize(file_path)
                print(
                    f"[Stage] ✓ Downloaded: {filename} ({file_size / 1024:.2f} KB)"
                )

                self.downloaded_urls.add(normalized_url)
                return file_path

            except requests.exceptions.Timeout:
                print(
                    f"[Stage] ✗ Timeout (attempt {attempt + 1}/{self.MAX_RETRIES}): {url}"
                )
                if attempt < self.MAX_RETRIES - 1:
                    sleep_time = self.RETRY_BACKOFF_FACTOR ** attempt
                    print(f"[Stage] ℹ Retrying in {sleep_time}s...")
                    time.sleep(sleep_time)

            except requests.exceptions.RequestException as e:
                print(
                    f"[Stage] ✗ Request failed (attempt {attempt + 1}/{self.MAX_RETRIES}): {e}"
                )
                if attempt < self.MAX_RETRIES - 1:
                    sleep_time = self.RETRY_BACKOFF_FACTOR ** attempt
                    time.sleep(sleep_time)

            except Exception as e:
                print(f"[Stage] ✗ Error saving file (attempt {attempt + 1}): {e}")
                if attempt < self.MAX_RETRIES - 1:
                    sleep_time = self.RETRY_BACKOFF_FACTOR ** attempt
                    time.sleep(sleep_time)
                if os.path.exists(file_path):
                    try:
                        os.remove(file_path)
                    except:
                        pass

        self.failed_urls.add(normalized_url)
        print(f"[Stage] ✗ Failed to download after {self.MAX_RETRIES} attempts: {url}")
        return None

    def resolve_and_download(
        self, text: str, tender_id: str, depth: int = 0
    ) -> List[LinkedDocument]:
        """
        Extract links from text and download documents

        Args:
            text: Text to extract links from
            tender_id: Source tender ID
            depth: Current recursion depth

        Returns:
            List of LinkedDocument objects
        """
        if depth >= self.max_depth:
            print(f"  ⚠️  Max depth {self.max_depth} reached, stopping recursion")
            return []

        # Extract links
        urls = self.extract_links(text)
        print(f"  → Found {len(urls)} document links at depth {depth}")

        # Limit links per level
        urls = urls[: self.max_links_per_level]

        linked_docs = []

        for url in urls:
            doc_type = self._get_document_type(url)

            linked_doc = LinkedDocument(
                url=url,
                source_tender_id=tender_id,
                document_type=doc_type,
                extraction_depth=depth,
            )

            # Download if it's a direct document link
            if doc_type in ["pdf", "docx"]:
                downloaded_path = self.download_file_raw(url)
                if downloaded_path:
                    linked_doc.downloaded_path = downloaded_path
                    linked_doc.status = "downloaded"
                else:
                    linked_doc.status = "failed"

            linked_docs.append(linked_doc)

        return linked_docs

    def cleanup(self):
        """Remove all downloaded files"""
        if not os.path.exists(self.download_dir):
            return

        for filename in os.listdir(self.download_dir):
            if filename.startswith("dl_"):
                file_path = os.path.join(self.download_dir, filename)
                try:
                    os.remove(file_path)
                    print(f"[Stage] Cleaned up: {filename}")
                except Exception as e:
                    print(f"[Stage] ⚠️  Failed to cleanup {filename}: {e}")


class RecursiveCrawler:
    """
    Recursively processes linked documents
    """

    def __init__(self, link_resolver: LinkResolver):
        self.link_resolver = link_resolver
        self.processed_documents: Set[str] = set()

    def crawl(
        self, initial_text: str, tender_id: str, max_depth: int = None
    ) -> Dict[int, List[LinkedDocument]]:
        """
        Recursively crawl and download linked documents

        Args:
            initial_text: Text from initial document
            tender_id: Source tender ID
            max_depth: Maximum recursion depth

        Returns:
            Dictionary mapping depth to list of LinkedDocument objects
        """
        if max_depth is None:
            from document_data_bot import constants

            max_depth = constants.MAX_RECURSION_DEPTH

        results = {}
        current_texts = [initial_text]

        for depth in range(max_depth):
            print(f"\n🔍 Crawling depth {depth}...")
            results[depth] = []

            for text in current_texts:
                # Extract and download links
                linked_docs = self.link_resolver.resolve_and_download(
                    text, tender_id, depth
                )
                results[depth].extend(linked_docs)

                # Collect text from downloaded documents for next iteration
                # (This would require text extraction - to be implemented)
                # For now, we just track the downloads

            if not results[depth]:
                print(f"  → No more documents found at depth {depth}")
                break

            print(f"  ✓ Found {len(results[depth])} documents at depth {depth}")

        return results
