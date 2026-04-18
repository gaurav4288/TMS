"""
Document processing pipeline
Flow: ROOT → RECURSIVE MERGE → PREPROCESS → LLM
"""

import os
import time
import traceback
import tempfile
import shutil
from datetime import datetime
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from django.utils import timezone
from pathlib import Path
from django.core.exceptions import ValidationError
from django.db import transaction

from document_data_bot.modules.extraction import TextExtractor
from document_data_bot.modules.extraction.docling_extractor import DoclingExtractor
from document_data_bot.modules.processing.normalizer import (
    NormalizationPipeline,
    TextChunk,
    estimate_tokens,
    get_chunk_strategy,
)
from document_data_bot.modules.processing import LLMExtractionEngine, RecursiveProcessor
from document_data_bot.modules.generation import MindMapJSONGenerator
from document_data_bot.models import TenderSchema, TenderChangeLog
from document_data_bot.constants import OLLAMA_MODEL_NAME, MAX_RECURSION_DEPTH
from document_data_bot.modules.utils.zip_utils import extract_zip_archive


@dataclass
class PipelineResult:
    tender_id: Optional[str] = None
    tender_obj: Optional[TenderSchema] = None
    extracted_schema: Optional[Dict[str, Any]] = None
    chunks: List[TextChunk] = None
    mindmap: List[Dict] = None
    processing_time: float = 0.0
    success: bool = True
    errors: List[str] = None
    stats: Dict[str, Any] = None
    created: Optional[bool] = None
    extracted_files: List[Dict[str, str]] = (
        None  # For ZIP: [{"name": "file.pdf", "path": "/tmp/..."}]
    )
    temp_cleanup_dir: Optional[str] = None  # Temp directory to cleanup after processing

    def __post_init__(self):
        self.errors = self.errors or []
        self.chunks = self.chunks or []
        self.mindmap = self.mindmap or []
        self.stats = self.stats or {}
        self.extracted_files = self.extracted_files or []


class DocumentProcessingPipeline:
    def __init__(
        self,
        chunk_size: int = 2500,
        chunk_overlap: int = 300,
        enable_deduplication: bool = True,
        is_generate_tree: bool = False,
        max_crawl_depth: int = MAX_RECURSION_DEPTH,
        dump_merged_text: bool = False,
        dump_dir: str = None,
    ):
        self.text_extractor = TextExtractor()
        self.docling_extractor = DoclingExtractor()

        # Dump merged docling output for testing
        self.dump_merged_text = dump_merged_text
        from document_data_bot import constants as _const

        self.dump_dir = dump_dir or _const.OUTPUT_MINDMAP_DIR

        self.normalizer = NormalizationPipeline(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            deduplicate=enable_deduplication,
        )

        self.llm_engine = LLMExtractionEngine()
        self.mindmap_generator = MindMapJSONGenerator(model=OLLAMA_MODEL_NAME)
        self.recursive_processor = RecursiveProcessor(
            max_depth=(
                max_crawl_depth if max_crawl_depth is not None else MAX_RECURSION_DEPTH
            ),
            max_docs=10,
        )

        self.is_generate_tree = is_generate_tree

    def _extract_text_from_zip(
        self,
        zip_path: str,
        docling_remote: bool = False,
        docling_remote_options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Extract and merge text from supported files inside ZIP archive."""
        temp_dir = tempfile.mkdtemp(prefix="tender_zip_")
        supported_ext = {".pdf", ".doc", ".docx", ".txt", ".xls", ".xlsx", ".xlsm"}
        text_extract_exts = {".pdf", ".doc", ".docx", ".txt"}

        merged_parts: List[str] = []
        processed_files: List[str] = []
        failed_files: List[str] = []
        extracted_file_info: List[Dict[str, str]] = (
            []
        )  # Store file paths for later saving

        try:
            extracted_entries = extract_zip_archive(
                zip_path=zip_path,
                destination_dir=temp_dir,
                allowed_extensions=supported_ext,
                flatten=False,
                recursive=True,
            )
            extracted_paths = sorted(
                [
                    (entry["safe_relative_path"], entry["extracted_path"])
                    for entry in extracted_entries
                ],
                key=lambda item: item[0],
            )

            if not extracted_paths:
                raise ValueError(
                    "No supported files found in ZIP. Supported: .pdf, .doc, .docx, .txt, .xls, .xlsx, .xlsm"
                )

            for rel_name, doc_path in extracted_paths:
                try:
                    extracted_file_info.append(
                        {
                            "name": os.path.basename(rel_name),
                            "path": doc_path,
                            "relative_name": rel_name,
                        }
                    )

                    file_ext = Path(rel_name).suffix.lower()
                    if file_ext not in text_extract_exts:
                        failed_files.append(f"{rel_name}: skipped (non-text file)")
                        continue

                    extracted_doc = None
                    if docling_remote:
                        try:
                            timeout = (
                                docling_remote_options.get("timeout")
                                if docling_remote_options
                                else None
                            )
                            extracted_doc = self.docling_extractor.extract_remote(
                                doc_path,
                                params=docling_remote_options or {},
                                timeout=timeout,
                            )
                        except Exception:
                            extracted_doc = None

                    if extracted_doc is None:
                        try:
                            extracted_doc = self.docling_extractor.extract_docling(
                                doc_path, None
                            )
                        except Exception:
                            extracted_doc = self.text_extractor.extract(doc_path, None)

                    text = (extracted_doc.text or "").strip()
                    if text:
                        merged_parts.append(f"\n\n# Source: {rel_name}\n\n{text}")
                        processed_files.append(rel_name)
                    else:
                        failed_files.append(f"{rel_name}: empty extracted text")
                except Exception as exc:
                    failed_files.append(f"{rel_name}: {exc}")

            if not merged_parts:
                raise ValueError("No extractable text found in ZIP files")

            return {
                "text": "\n".join(merged_parts),
                "processed_files": processed_files,
                "failed_files": failed_files,
                "extracted_file_info": extracted_file_info,
                "temp_dir": temp_dir,  # Don't cleanup yet - need files for saving
            }
        except Exception:
            # Only cleanup on failure
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise

    def process_file(
        self,
        file_path: str,
        tender_uuid: Optional[str] = None,
        user=None,
        docling_remote: bool = False,
        docling_remote_options: Optional[Dict[str, Any]] = None,
        progress_callback=None,
    ) -> PipelineResult:
        start_time = time.time()
        stats: Dict[str, Any] = {}

        def progress(step_name: str):
            if progress_callback:
                try:
                    progress_callback(step_name)
                except Exception as e:
                    print(f"[Pipeline] progress_callback error: {e}")

        try:
            print(f"\n[Pipeline] Processing: {os.path.basename(file_path)}")
            progress("Extracting text")

            file_ext = Path(file_path).suffix.lower()
            extracted = None
            extraction_method = "unknown"

            # Primary: Remote extraction API (http://0.0.0.0:8081/convert)
            # Fallback: Local Docling (DocumentConverter API or CLI) then built-in extractor
            if file_ext == ".zip":
                zip_result = self._extract_text_from_zip(
                    zip_path=file_path,
                    docling_remote=docling_remote,
                    docling_remote_options=docling_remote_options,
                )
                root_text = zip_result["text"]
                extraction_method = "zip_bundle"
                stats["extraction_method"] = "zip_bundle"
                stats["zip_mode"] = True
                stats["zip_documents_processed"] = len(
                    zip_result.get("processed_files", [])
                )
                stats["zip_documents_failed"] = len(zip_result.get("failed_files", []))
                stats["zip_extracted_files"] = zip_result.get("extracted_file_info", [])
                stats["zip_temp_dir"] = zip_result.get("temp_dir")
            elif docling_remote:
                # Try remote extraction first
                try:
                    timeout = (
                        docling_remote_options.get("timeout")
                        if docling_remote_options
                        else None
                    )
                    extracted = self.docling_extractor.extract_remote(
                        file_path,
                        params=docling_remote_options or {},
                        timeout=timeout,
                    )
                    print(
                        f"[Pipeline] ✅ Remote extraction successful using service: {docling_remote_options.get('service') if docling_remote_options else 'unknown'}"
                    )
                    stats["extraction_method"] = "remote"
                    stats["remote_service"] = (
                        docling_remote_options.get("service")
                        if docling_remote_options
                        else None
                    )
                    extraction_method = getattr(extracted, "extraction_method", "")
                except Exception as remote_err:
                    # Remote failed - fall back to local extraction
                    print(f"[Pipeline] ❌ Remote extraction failed: {remote_err}")
                    print(f"[Pipeline] ⚠ Falling back to local Docling extraction...")
                    stats["remote_error"] = str(remote_err)
                    stats["extraction_method"] = "local_fallback"

                    try:
                        extracted = self.docling_extractor.extract_docling(
                            file_path, None
                        )
                        print(
                            f"[Pipeline] ✅ Local Docling extraction successful ({extracted.extraction_method})"
                        )
                    except Exception as local_docling_err:
                        print(
                            f"[Pipeline] ❌ Local Docling failed: {local_docling_err}"
                        )
                        print(
                            f"[Pipeline] ⚠ Falling back to built-in text extractor..."
                        )
                        extracted = self.text_extractor.extract(file_path, None)
                        print(
                            f"[Pipeline] ✅ Built-in extractor successful ({extracted.extraction_method})"
                        )
                    extraction_method = getattr(extracted, "extraction_method", "")
            else:
                # Local-only mode (when docling_remote=False)
                extracted = self.docling_extractor.extract_docling(file_path, None)
                print(
                    f"[Pipeline] Extracted text using Docling ({extracted.extraction_method})"
                )
                stats["extraction_method"] = "local"
                extraction_method = getattr(extracted, "extraction_method", "")

            if file_ext != ".zip":
                if not extracted.text.strip():
                    raise ValueError("Empty extracted text")
                root_text = extracted.text

            # Record whether the extraction used a Docling method (remote/api/cli)
            stats["docling_used"] = extraction_method.startswith("docling")
            stats["docling_extraction_method"] = extraction_method

            print(f"[Pipeline] Original PDF text length: {len(root_text):,} chars")

            # Only perform recursive processing for mindmap generation
            if self.is_generate_tree and file_ext != ".zip":
                print("[Pipeline] Merging linked documents (mindmap mode)...")
                recursion_result = self.recursive_processor.process(
                    file_path, root_text=root_text
                )
                merged_text = recursion_result["merged_text"]

                if merged_text and len(merged_text.strip()) > len(root_text.strip()):
                    full_text = merged_text
                    print(
                        f"[Pipeline] Merged {len(self.recursive_processor.collected_text)} documents"
                    )
                else:
                    full_text = root_text
                    print("[Pipeline] No linked docs added")
            else:
                # For tender extraction, use only the root document (no recursive processing)
                full_text = root_text
                print("[Pipeline] Using root document only (tender extraction mode)")

            print(f"[Pipeline] Final text length after merge: {len(full_text):,} chars")

            # Apply text cleaning before chunking/LLM.
            # Previously this ran only for direct Docling extraction, so ZIP bundle
            # inputs skipped this stage entirely.
            try:
                should_clean_text = extraction_method.startswith("docling") or (
                    file_ext == ".zip"
                )

                if should_clean_text and full_text:
                    raw_md = full_text
                    if extracted and extraction_method.startswith("docling"):
                        raw_md = (
                            extracted.metadata.get("raw_md")
                            if extracted.metadata and "raw_md" in extracted.metadata
                            else getattr(extracted, "text", full_text)
                        )

                    try:
                        from document_data_bot.modules.processing.text_preprocessing import (
                            preprocess_docling_md,
                        )

                        cleaned_md = preprocess_docling_md(
                            raw_md, remove_hindi=True, debug=False
                        )
                        stats["text_cleaning_applied"] = True
                    except Exception as cleaning_error:
                        cleaned_md = raw_md
                        stats["text_cleaning_applied"] = False
                        stats["text_cleaning_error"] = str(cleaning_error)
                        print(
                            f"[Pipeline] WARNING: Cleaning failed, using raw text: {cleaning_error}"
                        )

                    # Swap cleaned markdown/text into memory so subsequent chunking/LLM use it.
                    full_text = cleaned_md
                    stats["text_cleaning_chars"] = len(full_text)

                    # Keep existing cleaned-markdown artifact for docling extraction flows.
                    if extraction_method.startswith("docling"):
                        from django.conf import settings

                        extracted_dir = os.path.join(
                            settings.MEDIA_ROOT, "extractedInfo"
                        )
                        os.makedirs(extracted_dir, exist_ok=True)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        base_name = os.path.splitext(os.path.basename(file_path))[0]
                        md_filename = f"{base_name}_{timestamp}.md"
                        md_path = os.path.join(extracted_dir, md_filename)

                        with open(md_path, "w", encoding="utf-8") as md_f:
                            md_f.write(full_text)

                        stats["docling_md_path"] = md_path
                        stats["docling_md_cleaned"] = True
                        stats["docling_md_clean_options"] = {
                            "remove_hindi_prefix": True
                        }
                        stats["docling_md_clean_chars"] = len(full_text)

                        try:
                            media_url = settings.MEDIA_URL.rstrip("/")
                        except Exception:
                            media_url = "/media"
                        stats["docling_md_url"] = (
                            f"{media_url}/extractedInfo/{md_filename}"
                        )

                        print(
                            f"[Pipeline] Saved cleaned Docling markdown to: {md_path} (url: {stats['docling_md_url']})"
                        )

                    print(
                        f"[Pipeline] Using cleaned text for subsequent processing (chars: {len(full_text)})"
                    )
            except Exception as cleaning_stage_error:
                print(
                    f"[Pipeline] WARNING: Text cleaning stage skipped: {cleaning_stage_error}"
                )

            # Optionally dump merged Docling output for testing
            if getattr(self, "dump_merged_text", False):
                try:
                    dump_dir = self.dump_dir
                    os.makedirs(dump_dir, exist_ok=True)
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    base_name = os.path.splitext(os.path.basename(file_path))[0]
                    txt_path = os.path.join(dump_dir, f"{base_name}_{timestamp}.txt")
                    md_path = os.path.join(dump_dir, f"{base_name}_{timestamp}.md")

                    meta = [
                        f"Source: {file_path}",
                        f"Extraction method: {extraction_method}",
                        f"Merged docs: {len(self.recursive_processor.collected_text) if getattr(self, 'recursive_processor', None) else 0}",
                    ]

                    header = "\n".join(meta) + "\n\n"

                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write(header)
                        f.write(full_text)

                    with open(md_path, "w", encoding="utf-8") as f:
                        from document_data_bot import constants as _const

                        f.write(_const.DUMP_MD_HEADER)
                        f.write(header)
                        f.write(full_text)

                    print(
                        f"[Pipeline] ✅ Dumped merged docling output to: {txt_path} and {md_path}"
                    )
                except Exception as e:
                    print(f"[Pipeline] ⚠ Could not dump merged text: {e}")

            # No pre-strip here; cleaning and any Hindi-prefix removal is applied
            # during saving of extracted Docling markdown and then swapped into memory.
            stats["raw_chars"] = len(full_text)
            stats["estimated_tokens"] = estimate_tokens(full_text)

            strategy = get_chunk_strategy(full_text)
            progress("Understanding layout")

            stats["chunk_strategy"] = strategy["strategy"]

            if strategy["strategy"] == "direct":
                chunks = [
                    TextChunk(
                        chunk_id=f"{Path(file_path).name}_full",
                        content=full_text,
                        chunk_index=0,
                        source_file=Path(file_path).name,
                    )
                ]
            else:
                self.normalizer.chunk_size = strategy["chunk_size"]
                self.normalizer.chunk_overlap = strategy["overlap"]
                chunks = self.normalizer.process(
                    full_text, source_file=Path(file_path).name
                )
            stats["chunks"] = len(chunks)
            print(
                f"[Pipeline] Created {len(chunks)} doc-aware chunks for mindmap generation"
            )

            if self.is_generate_tree:
                return self._generate_tree_result(
                    full_text=full_text,
                    tender_uuid=tender_uuid,
                    tender_file_name=Path(file_path).name,
                    start_time=start_time,
                    stats=stats,
                )

            progress("llm_processing")
            print(f"LLM for schema extraction")

            schema = self.llm_engine.extract(
                full_text, Path(file_path).name, progress_callback=progress
            )

            print(f"[Pipeline] LLM extracted")

            schema_values = schema.to_values() if schema else {}

            payload = self._build_model_payload(
                values=schema_values,
                pdf_path=None,
                source_name=Path(file_path).name,
                user=user,
                md_text=full_text,
            )
            print(f"[Pipeline] Model going to save with payload")
            with transaction.atomic():
                progress("saving_results")
                # Check if a tender with the same tender_number already exists
                existing = (
                    TenderSchema.objects.select_for_update()
                    .filter(tender_number=payload.get("tender_number"))
                    .first()
                )

                if existing:
                    # Compute field-level diff
                    diff = {}
                    for key, new_val in payload.items():
                        # Skip related user objects in diff formatting
                        if key in ["created_by", "updated_by"]:
                            continue

                        old_val = getattr(existing, key, None)
                        # Normalize datetimes to string for comparison
                        try:
                            old_cmp = (
                                old_val.isoformat()
                                if hasattr(old_val, "isoformat")
                                else old_val
                            )
                        except Exception:
                            old_cmp = old_val

                        new_cmp = (
                            new_val.isoformat()
                            if hasattr(new_val, "isoformat")
                            else new_val
                        )

                        if new_cmp is not None and str(old_cmp) != str(new_cmp):
                            diff[key] = {"old": old_cmp, "new": new_cmp}

                    # Create change log entry
                    try:
                        TenderChangeLog.objects.create(
                            tender=existing,
                            changed_by=(
                                user
                                if getattr(user, "is_authenticated", False)
                                else None
                            ),
                            diff=diff or None,
                            raw_extracted=schema_values or None,
                        )
                    except Exception as e:
                        print(f"[Pipeline] ⚠ Could not write change log: {e}")

                    # Apply updates to the existing tender (only update fields present in payload)
                    updated_fields = []
                    for key, val in payload.items():
                        if key in ["tender_id"]:
                            continue
                        if val is not None and str(getattr(existing, key, None)) != str(
                            val
                        ):
                            setattr(existing, key, val)
                            updated_fields.append(key)

                    # Always update updated_by and timestamp
                    if getattr(user, "is_authenticated", False):
                        existing.updated_by = user
                        updated_fields.append("updated_by")

                    if updated_fields:
                        existing.save(update_fields=list(set(updated_fields)))

                    tender_obj = existing
                else:
                    obj = TenderSchema(**payload)
                    try:
                        obj.full_clean()
                    except ValidationError as e:
                        print("\n🔥 FIELD VALIDATION ERROR:")
                        print(e.message_dict)
                        raise

                    obj.save()
                    tender_obj = obj

            progress("completed")

            return PipelineResult(
                tender_id=tender_obj.tender_id,
                tender_obj=tender_obj,
                extracted_schema=schema_values,
                chunks=chunks,
                processing_time=time.time() - start_time,
                success=True,
                stats=stats,
                created=(False if existing else True),
                extracted_files=stats.get("zip_extracted_files", []),
                temp_cleanup_dir=stats.get("zip_temp_dir"),
            )

        except Exception as exc:
            print("\n\n🔥 PIPELINE ERROR:")
            traceback.print_exc()
            progress("failed")

            return PipelineResult(
                tender_id=None,
                tender_obj=None,
                extracted_schema=None,
                chunks=[],
                processing_time=time.time() - start_time,
                success=False,
                errors=[str(exc)],
                stats=stats,
            )

    def _generate_tree_result(
        self,
        full_text: str,
        tender_uuid: Optional[str],
        tender_file_name: str,
        start_time: float,
        stats: Dict[str, Any],
    ) -> PipelineResult:
        # Standalone mode: Generate mindmap without DB persistence
        if not tender_uuid:
            print("[Pipeline] 📝 Standalone mindmap generation (no DB persistence)")

            mindmap_json = self.mindmap_generator.generate(
                raw_text=full_text,
                tender_id=f"standalone_{tender_file_name}",
                title=tender_file_name,
            )

            return PipelineResult(
                tender_id=f"standalone_{tender_file_name}",
                tender_obj=None,
                mindmap=mindmap_json,
                processing_time=time.time() - start_time,
                success=True,
                stats=stats,
            )

        # Database mode: Update existing tender with mindmap
        tender_obj = TenderSchema.objects.filter(tender_id=tender_uuid).first()
        if not tender_obj:
            raise ValueError(f"Tender not found with ID: {tender_uuid}")

        title = tender_obj.title or tender_obj.tender_number or tender_file_name
        tender_id_str = tender_obj.tender_id

        mindmap_json = self.mindmap_generator.generate(
            raw_text=full_text,
            tender_id=tender_id_str,
            title=title,
        )

        tender_obj.mindmap_json = mindmap_json
        tender_obj.md_text = full_text
        tender_obj.save(update_fields=["mindmap_json", "md_text", "updated_at"])

        return PipelineResult(
            tender_id=tender_id_str,
            tender_obj=tender_obj,
            mindmap=mindmap_json,
            chunks=[],
            processing_time=time.time() - start_time,
            success=True,
            stats=stats,
        )

    def _truncate_string(self, value: Any, max_len: int) -> Optional[str]:
        """Safely truncate string-like values to max_len characters."""
        if value is None:
            return None
        text = str(value).strip()
        if len(text) <= max_len:
            return text
        # Log truncation warning
        print(
            f"[Pipeline] ⚠ Truncating field to {max_len} chars (original {len(text)} chars)"
        )
        return text[:max_len]

    def _build_model_payload(
        self,
        values: Dict[str, Any],
        pdf_path: Optional[str],
        source_name: Optional[str] = None,
        user=None,
        md_text: Optional[str] = None,
    ) -> Dict[str, Any]:
        fallback_name = source_name or pdf_path or "tender_document"
        # Apply truncation according to model max_length constraints
        payload: Dict[str, Any] = {
            "tender_number": self._truncate_string(
                values.get("tender_number") or os.path.basename(fallback_name), 255
            ),
            "title": self._truncate_string(
                values.get("title") or "Tender Document", 500
            ),
            "source_portal": self._truncate_string(values.get("source_portal"), 255),
            "opening_date": self._parse_date(values.get("opening_date")),
            "closing_date": self._parse_date(values.get("closing_date")),
            "state": self._truncate_string(values.get("state"), 255),
            "pincode": self._truncate_string(values.get("pincode"), 50),
            "address": self._truncate_string(values.get("address"), 500),
            "emd_value": self._clean_numeric_string(values.get("emd_value")),
            "tender_value": self._clean_numeric_string(values.get("tender_value")),
            "value_derived_through_emd": self._coerce_bool_with_default(
                values.get("value_derived_through_emd"), default=False
            ),
            "eligibility": values.get("eligibility"),
            "year_of_experience": self._truncate_string(
                values.get("year_of_experience"), 255
            ),
            "past_performance": self._truncate_string(
                values.get("past_performance"), 500
            ),
            "oem_collaboration": self._coerce_bool_with_default(
                values.get("oem_collaboration"), default=False
            ),
            "data_points_oem": values.get("data_points_oem"),
            "minimum_turnover": self._parse_int(values.get("minimum_turnover")),
            "profitability_bidder": self._truncate_string(
                values.get("profitability_bidder"), 255
            ),
            "other_financial_criteria": values.get("other_financial_criteria"),
            "cash_rich": self._coerce_bool_with_default(
                values.get("cash_rich"), default=False
            ),
            "pre_bid_meeting_details": values.get("pre_bid_meeting_details"),
            "delivery_timeline": self._truncate_string(
                values.get("delivery_timeline"), 255
            ),
            "location_of_delivery": values.get("location_of_delivery"),
            "payment_terms": values.get("payment_terms"),
            "mii_preference": self._coerce_bool_with_default(
                values.get("mii_preference"), default=False
            ),
            "documents_required": values.get("documents_required"),
            "supply": self._coerce_bool_with_default(
                values.get("supply"), default=False
            ),
            "installation": self._coerce_bool_with_default(
                values.get("installation"), default=False
            ),
            "maintainance": self._coerce_bool_with_default(
                values.get("maintainance"), default=False
            ),
            "service": self._coerce_bool_with_default(
                values.get("service"), default=False
            ),
            "msme_startup_exemption": self._coerce_bool_with_default(
                values.get("msme_startup_exemption"), default=False
            ),
            "issuing_body": self._truncate_string(values.get("issuing_body"), 500),
            "description": values.get("description"),
            "md_text": md_text,
            "created_by": user if getattr(user, "is_authenticated", False) else None,
            "updated_by": user if getattr(user, "is_authenticated", False) else None,
        }

        return payload

    def _parse_date(self, value: Any) -> Optional[datetime]:
        if not value:
            return None

        if isinstance(value, datetime):
            # Make timezone-aware if it's naive
            if value.tzinfo is None:
                return timezone.make_aware(value)
            return value

        text = " ".join(str(value).split())
        # Support both DD-MM-YYYY and YYYY-MM-DD formats
        formats = [
            "%d-%m-%Y %H:%M:%S",  # DD-MM-YYYY HH:MM:SS
            "%d-%m-%Y %H:%M",  # DD-MM-YYYY HH:MM
            "%d-%m-%Y",  # DD-MM-YYYY
            "%Y-%m-%d %H:%M:%S",  # YYYY-MM-DD HH:MM:SS (LLM output)
            "%Y-%m-%d %H:%M",  # YYYY-MM-DD HH:MM
            "%Y-%m-%d",  # YYYY-MM-DD
            "%Y-%m-%dT%H:%M:%SZ",  # ISO format with Z
            "%Y-%m-%dT%H:%M:%S",  # ISO format without Z
        ]
        for fmt in formats:
            try:
                dt = datetime.strptime(text, fmt)
                # Make timezone-aware
                return timezone.make_aware(dt)
            except ValueError:
                continue
        return None

    def _coerce_bool(self, value: Any) -> Optional[bool]:
        if isinstance(value, bool):
            return value
        if value is None:
            return None

        text = str(value).strip().lower()
        if text in ["true", "yes", "y", "1", "t", "on"]:
            return True
        if text in ["false", "no", "n", "0", "f", "off"]:
            return False
        return None

    def _coerce_bool_with_default(self, value: Any, default: bool = False) -> bool:
        """Coerce value to boolean, returning default if None"""
        result = self._coerce_bool(value)
        return result if result is not None else default

    def _parse_int(self, value: Any) -> Optional[int]:
        cleaned = self._clean_numeric_string(value)
        if cleaned is None:
            return None
        try:
            return int(float(cleaned))
        except (TypeError, ValueError):
            return None

    def _clean_numeric_string(self, value: Any) -> Optional[str]:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        digits = "".join(ch for ch in text if ch.isdigit() or ch == ".")
        return digits or None
