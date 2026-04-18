"""
Management command to run the document processing pipeline
"""

import os
import json
from datetime import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from document_data_bot.pipeline import DocumentProcessingPipeline
from document_data_bot import constants


def process_single_document(file_path, **config):
    """Process a single document using DocumentProcessingPipeline"""
    pipeline = DocumentProcessingPipeline(
        chunk_size=config.get("chunk_size", 2500),
        enable_deduplication=config.get("enable_deduplication", True),
        is_generate_tree=config.get("is_generate_tree", False),
        max_crawl_depth=config.get("max_crawl_depth", 2),
    )

    # Get user if available
    user = User.objects.filter(is_superuser=True).first()

    return pipeline.process_file(file_path=file_path, user=user)


def process_folder(folder_path, recursive, **config):
    """Process all files in a folder"""
    results = []

    if recursive:
        # Walk through directory recursively
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith((".pdf", ".docx", ".doc", ".txt")):
                    file_path = os.path.join(root, file)
                    result = process_single_document(file_path, **config)
                    results.append(result)
    else:
        # Process only files in the given directory
        for file in os.listdir(folder_path):
            file_path = os.path.join(folder_path, file)
            if os.path.isfile(file_path) and file.lower().endswith(
                (".pdf", ".docx", ".doc", ".txt")
            ):
                result = process_single_document(file_path, **config)
                results.append(result)

    return results


class Command(BaseCommand):
    help = "Process tender documents through the complete pipeline"

    def add_arguments(self, parser):
        parser.add_argument("path", type=str, help="Path to file or folder to process")
        parser.add_argument(
            "--recursive", action="store_true", help="Process folders recursively"
        )
        parser.add_argument(
            "--no-ocr", action="store_true", help="Disable OCR for scanned documents"
        )
        parser.add_argument(
            "--no-crawl", action="store_true", help="Disable link crawling"
        )
        parser.add_argument(
            "--no-dedup", action="store_true", help="Disable deduplication"
        )
        parser.add_argument(
            "--chunk-size",
            type=int,
            default=2000,
            help="Chunk size for text splitting (default: 2000)",
        )
        parser.add_argument(
            "--crawl-depth",
            type=int,
            default=2,
            help="Maximum depth for link crawling (default: 2)",
        )
        parser.add_argument(
            "--generate-tree",
            action="store_true",
            help="Use Prompt 1 to generate mindmap JSON (no DB persistence)",
        )

    def handle(self, *args, **options):
        path = options["path"]

        # Validate path
        if not os.path.exists(path):
            self.stdout.write(self.style.ERROR(f"Path does not exist: {path}"))
            return

        # Configure pipeline

        config = {
            "enable_deduplication": not options["no_dedup"],
            "max_crawl_depth": options["crawl_depth"],
            "chunk_size": options["chunk_size"],
            "is_generate_tree": options["generate_tree"],
        }

        self.stdout.write(
            self.style.SUCCESS("\n🚀 Starting Document Processing Pipeline")
        )
        self.stdout.write("\nConfiguration:")
        for key, value in config.items():
            self.stdout.write(f"  • {key}: {value}")

        # Process based on path type
        if os.path.isfile(path):
            self.stdout.write(f"\n📄 Processing single file: {path}\n")
            result = process_single_document(path, **config)

            if result.success:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n✅ Successfully processed: {result.tender_id}"
                    )
                )
                self.stdout.write(f"   Processing time: {result.processing_time:.2f}s")

                # Only save DB JSON output if not in tree mode
                if not options.get("generate_tree"):
                    try:
                        os.makedirs(constants.OUTPUT_DBJSON_DIR, exist_ok=True)
                        base_name = os.path.splitext(os.path.basename(path))[0]
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        dbjson_path = os.path.join(
                            constants.OUTPUT_DBJSON_DIR, f"tender_{base_name}_{ts}.json"
                        )
                        payload = {
                            "tender_id": result.tender_id,
                            "tender_data": (
                                result.extracted_schema.to_dict()
                                if result.extracted_schema
                                else {}
                            ),
                            "extracted_data": (
                                result.tender_obj.extracted_data
                                if result.tender_obj
                                else None
                            ),
                            "processing_metadata": (
                                result.tender_obj.processing_metadata
                                if result.tender_obj
                                else None
                            ),
                            "mindmap": result.mindmap,
                            "mode": "json",
                        }
                        with open(dbjson_path, "w", encoding="utf-8") as f:
                            json.dump(payload, f, indent=2, ensure_ascii=False)
                        self.stdout.write(f"   Saved DB JSON: {dbjson_path}")
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(
                                f"   ⚠️  Failed to save dbjson output: {e}"
                            )
                        )

                # Save outputs for tree mode (HTML/JSON mindmap)
                if options.get("generate_tree") and result.mindmap:
                    try:
                        os.makedirs(constants.OUTPUT_MINDMAP_DIR, exist_ok=True)
                        base_name = os.path.splitext(os.path.basename(path))[0]
                        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                        html_path = os.path.join(
                            constants.OUTPUT_MINDMAP_DIR,
                            f"mindmap_{base_name}_{ts}.html",
                        )
                        json_path = os.path.join(
                            constants.OUTPUT_MINDMAP_DIR,
                            f"mindmap_{base_name}_{ts}.json",
                        )

                        # Support both dict-style mindmap (with 'html'/'json') and direct list output
                        if isinstance(result.mindmap, dict):
                            if result.mindmap.get("html"):
                                with open(html_path, "w", encoding="utf-8") as f:
                                    f.write(result.mindmap["html"])
                                self.stdout.write(f"   Saved HTML: {html_path}")

                            if result.mindmap.get("json"):
                                with open(json_path, "w", encoding="utf-8") as f:
                                    json.dump(
                                        result.mindmap["json"],
                                        f,
                                        indent=2,
                                        ensure_ascii=False,
                                    )
                                self.stdout.write(f"   Saved JSON: {json_path}")
                        else:
                            # Assume list-like mindmap JSON and save directly
                            with open(json_path, "w", encoding="utf-8") as f:
                                json.dump(
                                    {"mindmap": result.mindmap},
                                    f,
                                    indent=2,
                                    ensure_ascii=False,
                                )
                            self.stdout.write(f"   Saved JSON: {json_path}")
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(
                                f"   ⚠️  Failed to save mindmap outputs: {e}"
                            )
                        )
            else:
                self.stdout.write(self.style.ERROR("\n❌ Processing failed:"))
                for error in result.errors:
                    self.stdout.write(f"   • {error}")

        elif os.path.isdir(path):
            self.stdout.write(f"\n📁 Processing folder: {path}")
            self.stdout.write(f'   Recursive: {options["recursive"]}\n')

            results = process_folder(path, options["recursive"], **config)

            # Summary
            successful = sum(1 for r in results if r.success)
            total = len(results)

            self.stdout.write(self.style.SUCCESS("\n✅ Processing complete"))
            self.stdout.write(f"   Successful: {successful}/{total}")

            if successful < total:
                self.stdout.write(
                    self.style.WARNING(f"   Failed: {total - successful}")
                )

            # Only save DB JSON output for folder if not in tree mode
            if not options.get("generate_tree"):
                for r in results:
                    if r.success:
                        try:
                            os.makedirs(constants.OUTPUT_DBJSON_DIR, exist_ok=True)
                            base_name = os.path.splitext(
                                os.path.basename(r.tender_id or "document")
                            )[0]
                            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                            dbjson_path = os.path.join(
                                constants.OUTPUT_DBJSON_DIR,
                                f"tender_{base_name}_{ts}.json",
                            )
                            payload = {
                                "tender_id": r.tender_id,
                                "tender_data": (
                                    r.extracted_schema.to_dict()
                                    if r.extracted_schema
                                    else {}
                                ),
                                "extracted_data": (
                                    r.tender_obj.extracted_data
                                    if r.tender_obj
                                    else None
                                ),
                                "processing_metadata": (
                                    r.tender_obj.processing_metadata
                                    if r.tender_obj
                                    else None
                                ),
                                "mindmap": r.mindmap,
                                "mode": "json",
                            }
                            with open(dbjson_path, "w", encoding="utf-8") as f:
                                json.dump(payload, f, indent=2, ensure_ascii=False)
                            self.stdout.write(f"   Saved DB JSON: {dbjson_path}")
                        except Exception as e:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"   ⚠️  Failed to save dbjson output: {e}"
                                )
                            )

            # Save outputs for tree mode (folder)
            if options.get("generate_tree"):
                for r in results:
                    if r.success and r.mindmap:
                        try:
                            os.makedirs(constants.OUTPUT_MINDMAP_DIR, exist_ok=True)
                            base_name = os.path.splitext(
                                os.path.basename(r.tender_id or "document")
                            )[0]
                            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                            html_path = os.path.join(
                                constants.OUTPUT_MINDMAP_DIR,
                                f"mindmap_{base_name}_{ts}.html",
                            )
                            json_path = os.path.join(
                                constants.OUTPUT_MINDMAP_DIR,
                                f"mindmap_{base_name}_{ts}.json",
                            )

                            if r.mindmap.get("html"):
                                with open(html_path, "w", encoding="utf-8") as f:
                                    f.write(r.mindmap["html"])
                                self.stdout.write(f"   Saved HTML: {html_path}")

                            if r.mindmap.get("json"):
                                with open(json_path, "w", encoding="utf-8") as f:
                                    json.dump(
                                        r.mindmap["json"],
                                        f,
                                        indent=2,
                                        ensure_ascii=False,
                                    )
                                self.stdout.write(f"   Saved JSON: {json_path}")
                        except Exception as e:
                            self.stdout.write(
                                self.style.WARNING(
                                    f"   ⚠️  Failed to save mindmap outputs: {e}"
                                )
                            )

        else:
            self.stdout.write(self.style.ERROR(f"Invalid path: {path}"))
