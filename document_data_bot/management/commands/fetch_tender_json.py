from django.core.management.base import BaseCommand
from document_data_bot.models import TenderSchema
from document_data_bot import constants
import json
import os


class Command(BaseCommand):
    help = "Fetch all JSON fields for a tender from the database and print as JSON."

    def add_arguments(self, parser):
        parser.add_argument("tender_id", type=str, help="Tender ID (e.g., TNDR-1001) to fetch")

    def handle(self, *args, **options):
        tender_id = options["tender_id"]
        tender = TenderSchema.objects.filter(tender_id__iexact=tender_id).first()
        if not tender:
            self.stdout.write(self.style.ERROR(f"Tender {tender_id} not found"))
            return
        data = {
            "tender_id": tender.tender_id,
            "tender_number": tender.tender_number,
            "title": tender.title,
            "mindmap_json": tender.mindmap_json,
        }
        self.stdout.write(json.dumps(data, indent=2, ensure_ascii=False))
        # Save to output/dbjson
        try:
            os.makedirs(constants.OUTPUT_DBJSON_DIR, exist_ok=True)
            dbjson_path = os.path.join(
                constants.OUTPUT_DBJSON_DIR, f"fetch_{tender.tender_id}.json"
            )
            with open(dbjson_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            self.stdout.write(self.style.SUCCESS(f"Saved to {dbjson_path}"))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"Failed to save to dbjson: {e}"))
