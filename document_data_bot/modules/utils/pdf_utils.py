"""
PDF Utilities Module
Handles PDF text extraction and link extraction
"""

import re
from typing import List, Tuple
from pypdf import PdfReader


class PDFUtils:
    """Utility class for PDF operations"""

    @staticmethod
    def extract_text_from_pdf(pdf_path: str) -> str:
        """
        Extract text from PDF file

        Args:
            pdf_path: Path to PDF file

        Returns:
            Extracted text content
        """
        try:
            with open(pdf_path, "rb") as f:
                reader = PdfReader(f)
                text_content = []

                for page_num, page in enumerate(reader.pages, 1):
                    page_text = page.extract_text()
                    if page_text:
                        text_content.append(f"\n--- Page {page_num} ---\n{page_text}")

                return "\n".join(text_content)
        except Exception as e:
            print(f"  ✗ PDF text extraction failed: {e}")
            return ""

    @staticmethod
    def extract_links_from_pdf(pdf_path: str) -> List[Tuple[str, str]]:
        """
        Extract hyperlinks from PDF annotations and text.
        Handles embedded links (annotations) and plain text URLs.

        Args:
            pdf_path: Path to PDF file

        Returns:
            List of (url, description) tuples
        """
        links = []

        try:
            with open(pdf_path, "rb") as f:
                reader = PdfReader(f)
                print(f"  → Processing {len(reader.pages)} pages for links...")

                for page_num, page in enumerate(reader.pages, 1):
                    # Extract PDF link annotations (clickable links)
                    try:
                        if "/Annots" in page:
                            annots = page["/Annots"]
                            if annots:
                                # Resolve indirect objects
                                if hasattr(annots, "get_object"):
                                    annots = annots.get_object()

                                for annot in annots:
                                    try:
                                        annot_obj = (
                                            annot.get_object()
                                            if hasattr(annot, "get_object")
                                            else annot
                                        )

                                        # Check if it's a link annotation
                                        if annot_obj.get("/Subtype") == "/Link":
                                            url = None

                                            # Method 1: /A (Action) dictionary with /URI
                                            if "/A" in annot_obj:
                                                action = annot_obj["/A"]
                                                if hasattr(action, "get_object"):
                                                    action = action.get_object()

                                                if "/URI" in action:
                                                    url = str(action["/URI"])

                                            # Method 2: Direct /URI in annotation
                                            elif "/URI" in annot_obj:
                                                url = str(annot_obj["/URI"])

                                            # Method 3: /Dest (internal destination - could be file link)
                                            elif "/Dest" in annot_obj:
                                                dest = annot_obj["/Dest"]
                                                if isinstance(dest, str):
                                                    url = dest

                                            if url and url.strip():
                                                # Clean URL
                                                url = url.strip()
                                                # Extract readable text if available
                                                desc = annot_obj.get("/Contents", "")
                                                links.append(
                                                    (url, str(desc) if desc else "")
                                                )
                                                print(
                                                    f"    • Page {page_num}: Found annotation link → {url[:80]}"
                                                )

                                    except Exception as e:
                                        print(
                                            f"    ⚠ Failed to parse annotation on page {page_num}: {e}"
                                        )
                                        continue

                    except Exception as e:
                        print(
                            f"    ⚠ Error reading annotations on page {page_num}: {e}"
                        )

                    # Also extract plain text URLs
                    try:
                        text = page.extract_text()
                        if text:
                            # Pattern for http/https URLs
                            url_pattern = r'https?://[^\s<>"{}|\\^`\[\]()]+'
                            found_urls = re.findall(url_pattern, text)

                            for url in found_urls:
                                # Clean common trailing punctuation
                                url = url.rstrip(".,;:!?)")
                                if len(url) > 10:  # Reasonable URL length
                                    links.append((url, ""))
                                    print(
                                        f"    • Page {page_num}: Found text URL → {url[:80]}"
                                    )

                    except Exception as e:
                        print(
                            f"    ⚠ Error extracting text URLs on page {page_num}: {e}"
                        )

                print(f"  ✓ Total links found: {len(links)}")

        except Exception as e:
            print(f"  ✗ PDF link extraction failed: {e}")
            import traceback

            traceback.print_exc()

        # Remove duplicates while preserving order
        seen = set()
        unique_links = []
        for url, desc in links:
            if url not in seen:
                seen.add(url)
                unique_links.append((url, desc))

        return unique_links

    @staticmethod
    def extract_related_documents(text: str, max_refs: int = 20) -> List[str]:
        """
        Extract references to related documents from text.

        Looks for patterns like:
        - "Document Reference: ABC-123"
        - "Refer to Annex A"
        - "See attachment 1"
        - "RFP-2024-001"
        - Document IDs with various formats

        Args:
            text: Text content to search
            max_refs: Maximum number of references to return

        Returns:
            List of document reference strings
        """
        if not text:
            return []

        references = set()

        # Pattern 1: Explicit references
        patterns = [
            r"(?:Document|Doc|Reference|Ref|Annex|Attachment|Appendix|Schedule)\s*[:#]?\s*([A-Z0-9-_/]+)",
            r"(?:Tender|RFP|RFQ|EOI|NIT)\s*[:#-]?\s*([A-Z0-9-_/]+)",
            r"(?:refer to|see also|as per|mentioned in)\s+([A-Z][A-Z0-9-_/\s]{3,30})",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                clean_ref = match.strip()
                if 3 <= len(clean_ref) <= 50:  # Reasonable length
                    references.add(clean_ref)

        # Pattern 2: Document ID formats (e.g., ABC-123, DOC/2024/001)
        doc_id_pattern = r"\b([A-Z]{2,6}[-/]\d{2,6}(?:[-/][A-Z0-9]+)?)\b"
        doc_ids = re.findall(doc_id_pattern, text)
        references.update(doc_ids)

        # Pattern 3: File references
        file_pattern = r"\b([A-Za-z0-9_-]+\.(?:pdf|docx?|xlsx?|txt))\b"
        files = re.findall(file_pattern, text, re.IGNORECASE)
        references.update(files)

        # Convert to list and limit
        result = list(references)[:max_refs]
        return sorted(result)


# Legacy function exports for backward compatibility
def extract_text_from_pdf(pdf_path: str) -> str:
    """Legacy wrapper for backward compatibility"""
    return PDFUtils.extract_text_from_pdf(pdf_path)


def extract_links_from_pdf(pdf_path: str) -> List[Tuple[str, str]]:
    """Legacy wrapper for backward compatibility"""
    return PDFUtils.extract_links_from_pdf(pdf_path)


def extract_related_documents(text: str, max_refs: int = 20) -> List[str]:
    """Legacy wrapper for backward compatibility"""
    return PDFUtils.extract_related_documents(text, max_refs)
