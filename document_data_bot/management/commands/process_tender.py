"""
Management command to process tender PDFs with TenderSchema extraction
"""

import os
import sys
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User

from document_data_bot.models import TenderSchema
from document_data_bot.pipeline import DocumentProcessingPipeline


class Command(BaseCommand):
    help = "Process tender PDF to extract schema or generate mindmap"

    def add_arguments(self, parser):
        parser.add_argument(
            "file_path",
            type=str,
            help="Path to tender PDF file"
        )
        parser.add_argument(
            "--mode",
            type=str,
            choices=["schema", "mindmap"],
            default="schema",
            help="Processing mode: 'schema' (extract & create) or 'mindmap' (generate for existing tender)"
        )
        parser.add_argument(
            "--tender-id",
            type=str,
            help="Tender ID (e.g., TNDR-1001) of existing tender (required for mindmap mode)"
        )
        parser.add_argument(
            "--user",
            type=str,
            help="Username for created_by/updated_by (defaults to first superuser)"
        )

    def handle(self, *args, **options):
        file_path = options["file_path"]
        mode = options["mode"]
        tender_id = options.get("tender_id")
        username = options.get("user")

        # Validate file
        if not os.path.exists(file_path):
            self.stdout.write(
                self.style.ERROR(f"File not found: {file_path}")
            )
            return

        # Get user
        user = None
        if username:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.WARNING(f"User '{username}' not found, will use None")
                )
        else:
            user = User.objects.filter(is_superuser=True).first()
            if user:
                self.stdout.write(
                    self.style.SUCCESS(f"Using superuser: {user.username}")
                )

        # Schema mode: extract and create TenderSchema
        if mode == "schema":
            self.stdout.write(self.style.SUCCESS("\n=== SCHEMA EXTRACTION MODE ==="))
            self.stdout.write(f"Processing: {os.path.basename(file_path)}")

            pipeline = DocumentProcessingPipeline(is_generate_tree=False)
            result = pipeline.process_file(file_path=file_path, user=user)

            if not result.success:
                self.stdout.write(
                    self.style.ERROR(f"Processing failed: {', '.join(result.errors)}")
                )
                return

            self.stdout.write(self.style.SUCCESS("\n[SUCCESS] Tender created successfully"))
            self.stdout.write(f"  Tender ID: {result.tender_id}")
            self.stdout.write(f"  Title: {result.tender_obj.title}")
            self.stdout.write(f"  Tender Number: {result.tender_obj.tender_number}")
            self.stdout.write(f"  Source Portal: {result.tender_obj.source_portal}")
            self.stdout.write(f"  State: {result.tender_obj.state}")
            self.stdout.write(f"  Closing Date: {result.tender_obj.closing_date}")
            self.stdout.write(f"\n  Processing Time: {result.processing_time:.2f}s")
            self.stdout.write(f"  Chunks Created: {result.stats.get('chunks', 0)}")
            self.stdout.write(
                f"  Estimated Tokens: {result.stats.get('estimated_tokens', 0):,}"
            )

        # Mindmap mode: generate mindmap for existing tender
        elif mode == "mindmap":
            self.stdout.write(self.style.SUCCESS("\n=== MINDMAP GENERATION MODE ==="))

            if not tender_id:
                self.stdout.write(
                    self.style.ERROR("--tender-id is required for mindmap mode")
                )
                return

            tender_obj = TenderSchema.objects.filter(tender_id=tender_id).first()
            if not tender_obj:
                self.stdout.write(
                    self.style.ERROR(f"Tender not found with ID: {tender_id}")
                )
                return

            self.stdout.write(f"Processing: {os.path.basename(file_path)}")
            self.stdout.write(f"Tender: {tender_obj.tender_number} - {tender_obj.title}")

            pipeline = DocumentProcessingPipeline(is_generate_tree=True)
            result = pipeline.process_file(
                file_path=file_path,
                tender_uuid=str(tender_obj.id),
                user=user
            )

            if not result.success:
                self.stdout.write(
                    self.style.ERROR(f"Processing failed: {', '.join(result.errors)}")
                )
                return

            self.stdout.write(self.style.SUCCESS(f"\n[SUCCESS] Mindmap generated successfully"))
            self.stdout.write(f"  Tender ID: {result.tender_id}")

            if result.mindmap:
                node_count = len(result.mindmap) if isinstance(result.mindmap, list) else 1
                self.stdout.write(f"  Mind Map Nodes: {node_count}")

            self.stdout.write(f"  Processing Time: {result.processing_time:.2f}s")
            self.stdout.write(f"  Chunks Created: {result.stats.get('chunks', 0)}")
            self.stdout.write(
                f"  Estimated Tokens: {result.stats.get('estimated_tokens', 0):,}"
            )
