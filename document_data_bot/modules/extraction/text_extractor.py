"""
Text Extraction Layer
Handles PDF text extraction and OCR for scanned images
"""

import os
from typing import Optional, Dict
from dataclasses import dataclass
import pdfplumber
from pypdf import PdfReader
import re


@dataclass
class ExtractedText:
    """Represents extracted text with metadata"""

    text: str
    source_file: str
    extraction_method: str  # pdf_text, ocr, docx
    page_count: Optional[int] = None
    confidence: float = 1.0  # OCR confidence
    metadata: Dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class TextExtractor:
    """
    Universal text extraction system
    Supports:
    - PDF text extraction
    - OCR for scanned PDFs/images
    - DOCX extraction
    """

    def __init__(self, ocr_language: str = "eng"):
        """
        Args:
            ocr_language: Tesseract language code (eng, hin, etc.)
        """
        self.ocr_language = ocr_language
        # Pipeline can toggle OCR on/off at runtime via this flag
        self.ocr_enabled = True

    def extract(self, file_path: str, file_type: str = None) -> ExtractedText:
        """
        Main extraction method - automatically selects appropriate extractor

        Args:
            file_path: Path to file
            file_type: Type hint (pdf, image, docx)

        Returns:
            ExtractedText object
        """
        print(f"[Stage] Detecting file type for extraction: {file_path}")
        if not file_type:
            file_type = self._detect_type(file_path)
        print(f"[Stage] File type detected: {file_type}")
        if file_type == "pdf":
            print(f"[Stage] Extracting text from PDF: {file_path}")
            return self.extract_from_pdf(file_path)
        elif file_type == "image":
            print(f"[Stage] Extracting text from image: {file_path}")
            return self.extract_from_image(file_path)
        elif file_type == "docx":
            print(f"[Stage] Extracting text from DOCX: {file_path}")
            return self.extract_from_docx(file_path)
        elif file_type == "unknown":
            print(
                f"[Stage] Unsupported file type detected. Attempting plain text extraction: {file_path}"
            )
            return self.extract_as_plain_text(file_path)
        else:
            print(f"[Stage] Unsupported file type: {file_type}")
            raise ValueError(f"Unsupported file type: {file_type}")

    def extract_from_pdf(self, pdf_path: str) -> ExtractedText:
        """
        Extract text from PDF using pypdf primarily (previously PyPDF2) — more reliable for problematic PDFs.
        Falls back to OCR if text extraction yields poor results
        """
        print(f"[Stage] Starting PDF extraction: {pdf_path}")
        try:
            text_content = []
            extracted_pages = 0

            try:
                # Try PyPDF2 first - simpler and more robust
                with open(pdf_path, "rb") as f:
                    reader = PdfReader(f)
                    for page_num, page in enumerate(reader.pages, 1):
                        print(
                            f"  [Page {page_num}/{len(reader.pages)}]",
                            end=" ",
                            flush=True,
                        )
                        try:
                            # Wrap extract_text to catch parsing exceptions
                            try:
                                page_text = page.extract_text()
                            except KeyboardInterrupt:
                                raise
                            except Exception as pdf_error:
                                # On parsing error during extraction, skip this page
                                print(
                                    f"  [WARN] Page {page_num} extraction failed: {pdf_error}"
                                )
                                page_text = None

                            if (
                                page_text and len(page_text.strip()) > 10
                            ):  # Skip very short pages
                                text_content.append(
                                    f"\n--- Page {page_num} ---\n{page_text}"
                                )
                                extracted_pages += 1
                            print("OK")
                        except KeyboardInterrupt:
                            raise
                        except Exception as e:
                            # Skip problematic pages gracefully
                            print(f"SKIP ({type(e).__name__})")
                            continue
            except KeyboardInterrupt:
                raise
            except Exception as e:
                print(f"  PyPDF2 failed: {e}")
                # Fallback to pdfplumber
                try:
                    with pdfplumber.open(pdf_path) as pdf:
                        for page_num, page in enumerate(pdf.pages, 1):
                            print(
                                f"  [Page {page_num}/{len(pdf.pages)}]",
                                end=" ",
                                flush=True,
                            )
                            try:
                                page_text = page.extract_text(
                                    layout=False, x_tolerance=5, y_tolerance=5
                                )
                                if page_text and len(page_text.strip()) > 10:
                                    text_content.append(
                                        f"\n--- Page {page_num} ---\n{page_text}"
                                    )
                                    extracted_pages += 1
                                print("OK")
                            except KeyboardInterrupt:
                                raise
                            except Exception as e:
                                print(f"SKIP ({type(e).__name__})")
                                continue
                except Exception as fallback_error:
                    print(f"  pdfplumber also failed: {fallback_error}")
                    if extracted_pages == 0:
                        raise ValueError("No pages could be extracted from PDF")

            full_text = "\n".join(text_content)

            # Check if text extraction was successful
            # If very little text or lots of garbled chars, it might be scanned
            if len(full_text.strip()) < 100 or self._is_likely_scanned(full_text):
                print("  PDF appears to be scanned")
                if self.ocr_available and self.ocr_enabled:
                    print("  Attempting OCR...")
                    return self._ocr_pdf(pdf_path, extracted_pages)
                else:
                    print("  OCR disabled or not available; returning raw text")

            return ExtractedText(
                text=full_text,
                source_file=os.path.basename(pdf_path),
                extraction_method="pdf_text",
                page_count=extracted_pages,
                metadata={
                    "total_pages": extracted_pages,
                    "extracted_pages": extracted_pages,
                },
            )

        except KeyboardInterrupt:
            raise
        except Exception as e:
            print(f"  PDF extraction failed: {e}")
            # Try OCR as fallback
            if self.ocr_available:
                print(f"  Attempting OCR fallback...")
                return self._ocr_pdf(pdf_path, None)
            raise

    def extract_as_plain_text(self, file_path: str) -> ExtractedText:
        """Fallback: Extract text from plain text files."""
        print(f"[Stage] Extracting plain text: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                text = f.read()
            return ExtractedText(
                text=text,
                source_file=os.path.basename(file_path),
                extraction_method="plain_text",
                metadata={"file_size": os.path.getsize(file_path)},
            )
        except Exception as e:
            print(f"  ✗ Plain text extraction failed: {e}")
            raise

    def _detect_type(self, file_path: str) -> str:
        """Detect file type from extension"""
        ext = file_path.lower().split(".")[-1]
        if ext == "pdf":
            return "pdf"
        elif ext in ["doc", "docx"]:
            return "docx"
        elif ext in ["png", "jpg", "jpeg", "tiff", "tif"]:
            return "image"
        return "unknown"

    def _is_likely_scanned(self, text: str) -> bool:
        """
        Heuristic to detect if PDF was scanned
        Checks for unusual character patterns
        """
        if len(text.strip()) < 100:
            return True

        # Check ratio of valid words to garbage
        words = text.split()
        if len(words) < 50:
            return True

        # Check for excessive special characters
        special_char_ratio = sum(
            1 for c in text if not c.isalnum() and not c.isspace()
        ) / len(text)
        if special_char_ratio > 0.3:
            return True

        return False

    @staticmethod
    def extract_links_from_pdf(pdf_path: str) -> list[tuple[str, str]]:
        """Extract links from PDF annotations and text"""
        from document_data_bot.modules.utils.pdf_utils import extract_links_from_pdf

        return extract_links_from_pdf(pdf_path)

    @staticmethod
    def extract_links_from_text(text: str) -> list[str]:
        """Extract URLs from text"""
        url_pattern = r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+"
        return list(set(re.findall(url_pattern, text)))
