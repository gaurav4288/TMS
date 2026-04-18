from django.core.management.base import BaseCommand
from document_data_bot.models import Tender, DocumentChunk, TenderDocumentLink


class Command(BaseCommand):
    help = "Delete all data from Tender, DocumentChunk, TenderDocumentLink"

    def handle(self, *args, **kwargs):
        TenderDocumentLink.objects.all().delete()
        DocumentChunk.objects.all().delete()
        Tender.objects.all().delete()
        self.stdout.write(self.style.SUCCESS("✅ All tender-related data deleted"))
