"""
Link Resolver & Crawler
Extracts URLs from documents, downloads linked PDFs/DOCs, and recursively processes them
"""

import os
import re
import requests
from typing import List, Dict, Optional
from dataclasses import dataclass
from urllib.parse import urlparse, urljoin
import time




@dataclass
class LinkedDocument:
    """Represents a discovered linked document"""

    url: str
    source_tender_id: str
    document_type: str  # pdf, docx, html
    downloaded_path: Optional[str] = None
    extraction_depth: int = 0
    status: str = "pending"  # pending, downloaded, processed, failed


class LinkResolver:
    """
    Discovers and resolves links in tender documents
    Downloads referenced PDFs/DOCs
    Supports recursive crawling with depth limit
    """

    def __init__(
        self,
        download_dir: str = None,
        max_depth: int = None,
        max_links_per_level: int = None,
        timeout: int = None,
    ):
        # Use constants if not explicitly provided
        from document_data_bot import constants
        download_dir = download_dir if download_dir is not None else constants.DOWNLOAD_DIR
        max_depth = max_depth if max_depth is not None else constants.MAX_RECURSION_DEPTH
        max_links_per_level = max_links_per_level if max_links_per_level is not None else constants.MAX_LINKS_PER_LEVEL
        timeout = timeout if timeout is not None else constants.RECURSION_TIMEOUT_SECONDS
        """
        Args:
            download_dir: Directory to save downloaded documents
            max_depth: Maximum recursion depth
            max_links_per_level: Maximum links to follow per document
            timeout: Request timeout in seconds
        """
        self.download_dir = download_dir
        self.max_depth = max_depth
        self.max_links_per_level = max_links_per_level
        self.timeout = timeout
        self.downloaded_urls = set()  # Track to avoid duplicates

        # Create download directory
        os.makedirs(self.download_dir, exist_ok=True)

    def extract_links(self, text: str, base_url: Optional[str] = None) -> List[str]:
        """
        Extract all URLs from text
        """
        print("[Stage] Extracting links from text...")
        # Pattern for URLs
        url_pattern = (
            r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        )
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

        # Download all URLs (not just documents)
        document_urls = urls

        # Remove duplicates while preserving order
        seen = set()
        unique_urls = []
        for url in document_urls:
            if url not in seen:
                seen.add(url)
                unique_urls.append(url)

        print(f"[Stage] Returning {len(unique_urls[:self.max_links_per_level])} unique URLs for download.")
        return unique_urls[: self.max_links_per_level]

    def download_document(self, url: str, filename: Optional[str] = None) -> Optional[str]:
        """
        Download document from URL

        Args:
            url: URL to download from
            filename: Optional custom filename

        Returns:
            Path to downloaded file, or None if failed
        """
        # Only try to download if it's a likely document AND relevant (e.g., ATC, additional requirements)
        if not (self._is_document_url(url) and self._is_relevant_document_url(url)):
            print(f"[Stage] Skipping non-relevant document URL: {url}")
            return None
        # Skip if already downloaded
        if url in self.downloaded_urls:
            print(f"[Stage] ⚠️  Already downloaded: {url}")
            return None

        try:
            print(f"[Stage] → Downloading: {url}")

            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

            response = requests.get(url, headers=headers, timeout=self.timeout, stream=True)
            response.raise_for_status()

            # Determine filename
            if not filename:
                filename = self._generate_filename(url, response.headers.get("Content-Type"))

            file_path = os.path.join(self.download_dir, filename)

            # Save file
            with open(file_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

            file_size = os.path.getsize(file_path)
            print(f"[Stage] ✓ Downloaded: {filename} ({file_size / 1024:.2f} KB)")

            self.downloaded_urls.add(url)
            return file_path

        except requests.exceptions.Timeout:
            print(f"[Stage] ✗ Timeout downloading: {url}")
        except requests.exceptions.RequestException as e:
            print(f"[Stage] ✗ Failed to download: {e}")
        except Exception as e:
            print(f"[Stage] ✗ Error saving file: {e}")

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

        linked_docs = []

        for url in urls:
            doc_type = self._get_document_type(url)

            linked_doc = LinkedDocument(
                url=url, source_tender_id=tender_id, document_type=doc_type, extraction_depth=depth
            )

            # Download if it's a direct document link
            if doc_type in ["pdf", "docx"]:
                downloaded_path = self.download_document(url)
                if downloaded_path:
                    linked_doc.downloaded_path = downloaded_path
                    linked_doc.status = "downloaded"
                else:
                    linked_doc.status = "failed"

            linked_docs.append(linked_doc)

            # Rate limiting
            time.sleep(0.5)

        return linked_docs

    def _is_document_url(self, url: str) -> bool:
        """Check if URL likely points to a document"""
        document_extensions = [".pdf", ".doc", ".docx", ".xls", ".xlsx"]
        url_lower = url.lower()

        # Check file extension
        if any(url_lower.endswith(ext) for ext in document_extensions):
            return True

        # Check for document-related keywords in URL
        doc_keywords = ["download", "document", "attachment", "file", "tender", "rfp", "nit"]
        if any(keyword in url_lower for keyword in doc_keywords):
            return True

        return False

    def _is_relevant_document_url(self, url: str) -> bool:
        """Check if URL points to a relevant document (ATC, additional requirements, etc.)"""
        url_lower = url.lower()
        # Keywords indicating relevant documents
        relevant_keywords = ["atc", "additional", "requirements", "terms", "conditions", "specifications", "tender", "bid"]
        if any(keyword in url_lower for keyword in relevant_keywords):
            return True
        return False
        """Determine document type from URL"""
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

    def _generate_filename(self, url: str, content_type: Optional[str] = None) -> str:
        """Generate filename from URL and content type"""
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

        # Add timestamp to avoid collisions
        timestamp = int(time.time())
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{timestamp}{ext}"

        return filename

    def _get_extension_from_content_type(self, content_type: Optional[str]) -> str:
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


class RecursiveCrawler:
    """
    Recursively processes linked documents
    """

    def __init__(self, link_resolver: LinkResolver):
        self.link_resolver = link_resolver
        self.processed_documents = set()

    def crawl(
        self, initial_text: str, tender_id: str, max_depth: int = None
    ) -> Dict[int, List[LinkedDocument]]:
        if max_depth is None:
            from document_data_bot import constants
            max_depth = constants.MAX_RECURSION_DEPTH
        """
        Recursively crawl and download linked documents

        Args:
            initial_text: Text from initial document
            tender_id: Source tender ID
            max_depth: Maximum recursion depth

        Returns:
            Dictionary mapping depth to list of LinkedDocument objects
        """
        results = {}
        current_texts = [initial_text]

        for depth in range(max_depth):
            print(f"\n🔍 Crawling depth {depth}...")
            results[depth] = []

            for text in current_texts:
                # Extract and download links
                linked_docs = self.link_resolver.resolve_and_download(text, tender_id, depth)
                results[depth].extend(linked_docs)

                # Collect text from downloaded documents for next iteration
                # (This would require text extraction - to be implemented)
                # For now, we just track the downloads

            if not results[depth]:
                print(f"  → No more documents found at depth {depth}")
                break

            print(f"  ✓ Found {len(results[depth])} documents at depth {depth}")

        return results
