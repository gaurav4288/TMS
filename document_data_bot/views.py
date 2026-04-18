import os
import logging
import traceback
import json
import time
import uuid
import tempfile
import html
from document_data_bot.realtime import redis_client
import redis
from django.conf import settings
from django.http import StreamingHttpResponse
from django.utils import timezone
from django.db.models import Q, Count
from django.http import HttpResponse
from django.utils.dateparse import parse_datetime
from rest_framework import request, viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.pagination import PageNumberPagination
from rest_framework.renderers import BaseRenderer
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
import openpyxl
from openpyxl.styles import Font, Alignment

from document_data_bot.models import TenderSchema
from document_data_bot.serializers import (
    TenderSchemaSerializer,
    TenderSchemaListSerializer,
    TenderSchemaMindMapSerializer,
)
from document_data_bot.pipeline import DocumentProcessingPipeline
from document_data_bot.background import executor
from document_data_bot.services import process_tender_async
from document_data_bot.modules.generation import MindMapJSONGenerator
from document_data_bot.modules.utils.upload_validation import (
    validate_file_upload,
    cleanup_temp_file,
)


logger = logging.getLogger(__name__)


class EventStreamRenderer(BaseRenderer):
    media_type = "text/event-stream"
    format = "event-stream"
    charset = None
    render_style = "binary"

    def render(self, data, accepted_media_type=None, renderer_context=None):
        return data


class TenderSchemaPagination(PageNumberPagination):
    """Custom pagination for TenderSchema"""

    page_query_param = "page"
    page_size_query_param = "rows_per_page"
    page_size = 10
    max_page_size = 100

    def get_paginated_response(self, data):
        from rest_framework.response import Response

        return Response(
            {
                "count": self.page.paginator.count,
                "page": self.page.number,
                "rows_per_page": self.page.paginator.per_page,
                "next": self.get_next_link(),
                "previous": self.get_previous_link(),
                "results": data,
            }
        )


class TenderSchemaViewSet(viewsets.ModelViewSet):
    """
    ViewSet for TenderSchema CRUD operations with advanced filtering, search, and sorting.

    Endpoints:
    - GET /api/tenders/ - List all tenders (with pagination, search, filter, sort)
    - POST /api/tenders/ - Create tender (upload PDF and extract)
    - GET /api/tenders/{tender_id}/ - Retrieve tender detail
    - PUT/PATCH /api/tenders/{tender_id}/ - Update tender
    - DELETE /api/tenders/{tender_id}/ - Delete tender
    - POST /api/tenders/{tender_id}/generate_mindmap/ - Generate mindmap for tender
    """

    queryset = TenderSchema.objects.all().order_by("-created_at")
    serializer_class = TenderSchemaSerializer
    pagination_class = TenderSchemaPagination
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = "tender_id"
    lookup_url_kwarg = "tender_id"

    # Default ordering
    ordering = ["-created_at"]

    def get_permissions(self):
        """
        Allow anyone to list/retrieve/preview_pdf, but require authentication for create/update/delete
        """
        if self.action in ["list", "retrieve", "preview_pdf"]:
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_serializer_class(self):
        """
        Use different serializers for list vs detail views
        """
        print(f"Action: {self.action}")  # DEBUG
        if self.action == "list":
            return TenderSchemaListSerializer
        elif self.action == "generate_mindmap":
            return TenderSchemaMindMapSerializer
        return TenderSchemaSerializer
    
    # def retrieve(self, request, *args, **kwargs):
    #     print("LOOKING FOR:", kwargs)
    #     return super().retrieve(request, *args, **kwargs)

    def get_queryset(self):
        """
        Custom filtering with advanced query parameters
        """

        qs = TenderSchema.objects.all()
        if self.action != "list":
            return qs
        params = self.request.query_params

        visibility = params.get("visibility")
        if visibility and visibility.lower() == "live":
            today = timezone.now().date()
            qs = qs.filter(closing_date__gte=today)
        else:
            # archive tenders by year
            today = timezone.now().date()
            qs = qs.filter(closing_date__lt=today)

        filters_raw = params.get("filters")

        if filters_raw:
            try:
                filter_list = json.loads(filters_raw)

                for f in filter_list:
                    field = f.get("field")
                    type_ = f.get("type")

                    if type_ == "value":
                        value = f.get("value")
                        qs = qs.filter(**{field: value})

                    elif type_ == "date_range":
                        start = f.get("start")
                        end = f.get("end")

                        if start:
                            qs = qs.filter(**{f"{field}__gte": parse_datetime(start)})
                        if end:
                            qs = qs.filter(**{f"{field}__lte": parse_datetime(end)})

            except Exception as e:
                print("❌ FILTER ERROR:", e)

        # Advanced search (in addition to DRF SearchFilter)
        search = params.get("search")
        if search:
            qs = qs.filter(
                Q(tender_id__icontains=search)
                | Q(tender_number__icontains=search)
                | Q(title__icontains=search)
                | Q(source_portal__icontains=search)
                | Q(state__icontains=search)
                | Q(issuing_body__icontains=search)
            )

        # Advanced sorting (JSON format)
        sort_raw = params.get("sort")
        if sort_raw:
            try:
                sort_list = json.loads(sort_raw)
                ordering = []
                for s in sort_list:
                    field = s.get("field")
                    direction = s.get("direction", "asc")
                    if direction == "desc":
                        ordering.append("-" + field)
                    else:
                        ordering.append(field)
                qs = qs.order_by(*ordering)
            except Exception as e:
                logger.error(f"Sort parsing error: {e}")
        else:
            qs = qs.order_by("-created_at")
        return qs
    

    def create(self, request, *args, **kwargs):
        """
        Upload PDF and extract schema to create TenderSchema instance.
        Requires 'file' in multipart form data.
        """
        try:
            # If client posted JSON (raw extracted schema), save directly without LLM/file processing
            content_type = request.content_type or ""
            if content_type.startswith("application/json") and request.data:
                user = request.user if request.user.is_authenticated else None

                incoming_tender_id = request.data.get("tender_id")
                incoming_md_text = request.data.get("md_text")

                if incoming_tender_id:
                    existing = TenderSchema.objects.filter(
                        tender_id=incoming_tender_id
                    ).first()
                    if existing:
                        if incoming_md_text is not None:
                            existing.md_text = incoming_md_text
                        if user:
                            existing.updated_by = user
                        existing.save(
                            update_fields=[
                                *(["md_text"] if incoming_md_text is not None else []),
                                *(["updated_by"] if user else []),
                                "updated_at",
                            ]
                        )
                        serializer = self.get_serializer(existing)
                        return Response(
                            {
                                "message": "Tender updated successfully",
                                "tender_id": existing.tender_id,
                                "tender": serializer.data,
                            },
                            status=status.HTTP_200_OK,
                        )

                serializer = self.get_serializer(data=request.data)
                serializer.is_valid(raise_exception=True)
                # Save with audit fields
                if user:
                    serializer.save(created_by=user, updated_by=user)
                else:
                    serializer.save()

                instance = serializer.instance
                return Response(
                    {
                        "message": "Schema created successfully",
                        "tender_id": instance.tender_id,
                        "extracted_schema": request.data,
                    },
                    status=status.HTTP_201_CREATED,
                )

            # Otherwise expect multipart upload with 'file'
            if "file" not in request.FILES:
                return Response(
                    {"error": "No file uploaded"}, status=status.HTTP_400_BAD_REQUEST
                )

            uploaded_file = request.FILES["file"]
            logger.info(
                f"File received: {uploaded_file.name} ({uploaded_file.size} bytes)"
            )
            print(f"\n[API] 📁 File received: {uploaded_file.name}")

            # VALIDATE FILE UPLOAD
            is_valid, error_msg = validate_file_upload(uploaded_file)
            if not is_valid:
                logger.warning(f"File validation failed: {error_msg}")
                return Response(
                    {"error": "File validation failed", "details": error_msg},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            print(f"[API] ✓ File validation passed")

            # Save as temporary file only (do not persist upload in storage)
            file_ext = os.path.splitext(uploaded_file.name)[1] or ".tmp"
            safe_stem = "".join(
                ch for ch in os.path.splitext(uploaded_file.name)[0] if ch.isalnum()
            )[:24]
            temp_prefix = f"temp_{safe_stem}_" if safe_stem else "temp_upload_"

            with tempfile.NamedTemporaryFile(
                delete=False, suffix=file_ext, prefix=temp_prefix
            ) as temp_file:
                for chunk in uploaded_file.chunks():
                    temp_file.write(chunk)
                file_path = temp_file.name

            print(f"[API] 🧪 File stored temporarily at: {file_path}")

            print(f"[API] 🔄 Processing file from: {file_path}")
            user = request.user if request.user.is_authenticated else None
            extraction_params = {
                "service": request.query_params.get("service", "docling"),
            }

            # ===== START BACKGROUND JOB =====
            job_id = str(uuid.uuid4())

            executor.submit(
                process_tender_async,
                job_id,
                file_path,
                user,
                extraction_params,
                uploaded_file.name,
            )

            # ===== RETURN IMMEDIATELY =====

            return Response(
                {
                    "message": "Processing started",
                    "job_id": job_id,
                    "status": "processing",
                },
                status=status.HTTP_202_ACCEPTED,
            )

        except Exception as exc:

            logger.error(traceback.format_exc())

            # Cleanup temp file if created
            try:
                if "file_path" in locals():
                    cleanup_temp_file(file_path)
            except:
                pass

            return Response(
                {"error": "Internal server error", "message": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def perform_create(self, serializer):
        """Set created_by and updated_by on create"""
        if self.request.user.is_authenticated:
            serializer.save(created_by=self.request.user, updated_by=self.request.user)
        else:
            serializer.save()

    def perform_update(self, serializer):
        """Set updated_by on update"""
        if self.request.user.is_authenticated:
            serializer.save(updated_by=self.request.user)
        else:
            serializer.save()

    def destroy(self, request, *args, **kwargs):
        """Delete tender with custom response"""
        try:
            instance = self.get_object()
            tender_id = instance.tender_id
            self.perform_destroy(instance)
            return Response(
                {"message": "Tender deleted successfully", "tender_id": tender_id},
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            logger.error(f"Delete tender error: {exc}")
            return Response(
                {"error": "Internal server error", "message": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[AllowAny],
        renderer_classes=[EventStreamRenderer],
    )
    def progress_stream(self, request):

        job_id = request.query_params.get("job_id")

        if not job_id:
            return Response({"error": "job_id required"}, status=400)

        channel = f"tender_progress:{job_id}"

        def event_stream():

            pubsub_client = redis.from_url(settings.REDIS_URL, decode_responses=True)
            pubsub = pubsub_client.pubsub()

            try:

                pubsub.subscribe(channel)

                # Initial handshake
                yield f"data: {json.dumps({'type':'connected','job_id':job_id})}\n\n"

                while True:

                    message = pubsub.get_message(
                        ignore_subscribe_messages=True, timeout=1
                    )

                    if message:

                        data = message["data"]

                        print("SSE RECEIVED:", data)  # DEBUG

                        yield f"data: {data}\n\n"

                        parsed = json.loads(data)

                        if parsed.get("status") in ["completed", "failed"]:
                            break

                    time.sleep(0.1)

            finally:
                pubsub.close()

        response = StreamingHttpResponse(
            event_stream(),
            content_type="text/event-stream",
        )

        response["Cache-Control"] = "no-cache"
        response["X-Accel-Buffering"] = "no"

        return response

    @action(detail=True, methods=["post"], permission_classes=[AllowAny])
    def generate_mindmap(self, request, tender_id=None):
        """
        Generate mindmap JSON for an existing TenderSchema.

        POST /api/tenders/{tender_id}/generate_mindmap/
        """
        try:
            tender_obj = self.get_object()

            user = request.user if request.user.is_authenticated else None

            # Prefer md_text stored in DB for mindmap generation
            if tender_obj.md_text and tender_obj.md_text.strip():
                mindmap_generator = MindMapJSONGenerator()
                title = (
                    tender_obj.title or tender_obj.tender_number or tender_obj.tender_id
                )
                mindmap_json = mindmap_generator.generate(
                    raw_text=tender_obj.md_text,
                    tender_id=str(tender_obj.tender_id),
                    title=title,
                )
                tender_obj.mindmap_json = mindmap_json
                if user:
                    tender_obj.updated_by = user
                tender_obj.save(
                    update_fields=[
                        "mindmap_json",
                        *(["updated_by"] if user else []),
                        "updated_at",
                    ]
                )

                serializer = TenderSchemaMindMapSerializer(tender_obj)
                return Response(
                    {
                        "message": "Mindmap generated successfully",
                        "tender_id": tender_obj.tender_id,
                        "tender": serializer.data,
                        "mindmap": mindmap_json,
                        "stats": {"source": "db_md_text"},
                    },
                    status=status.HTTP_200_OK,
                )

            return Response(
                {
                    "error": "No md_text found for this tender",
                    "message": "Upload/process a document first so md_text is available.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        except Exception as exc:
            error_msg = str(exc)
            error_trace = traceback.format_exc()
            logger.error(f"Generate mindmap error: {error_msg}\n{error_trace}")
            return Response(
                {"error": "Internal server error", "message": error_msg},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(
        detail=True,
        methods=["get"],
        permission_classes=[AllowAny],
        authentication_classes=[],
    )
    def preview_pdf(self, request, tender_id=None):
        """
        Preview extracted markdown text for a tender.

        GET /api/tenders/{tender_id}/preview_pdf/
        """
        try:
            tender_obj = self.get_object()

            if not tender_obj.md_text or not tender_obj.md_text.strip():
                return Response(
                    {"error": "No extracted markdown text associated with this tender"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            title = tender_obj.title or tender_obj.tender_number or tender_obj.tender_id
            escaped_title = html.escape(str(title))
            markdown_text_json = json.dumps(tender_obj.md_text)

            html_doc = f"""<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Preview - {escaped_title}</title>
  <style>
    body {{ margin: 0; font-family: Inter, system-ui, -apple-system, sans-serif; background: #f8fafc; color: #0f172a; }}
    .wrap {{ max-width: 1100px; margin: 24px auto; padding: 0 16px; }}
    .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 14px; overflow: hidden; box-shadow: 0 10px 30px rgba(2,6,23,0.06); }}
    .head {{ padding: 14px 18px; background: linear-gradient(90deg,#4f46e5,#7c3aed); color: #fff; font-weight: 700; }}
    .meta {{ padding: 10px 18px; border-bottom: 1px solid #e2e8f0; font-size: 12px; color: #475569; }}
        .content {{ padding: 18px; line-height: 1.65; font-size: 14px; color: #1e293b; }}
        .content h1, .content h2, .content h3, .content h4 {{ color: #0f172a; margin: 1.1em 0 0.6em; line-height: 1.3; }}
        .content h1 {{ font-size: 1.55rem; }}
        .content h2 {{ font-size: 1.3rem; }}
        .content h3 {{ font-size: 1.1rem; }}
        .content p {{ margin: 0.7em 0; }}
        .content ul, .content ol {{ padding-left: 1.5rem; margin: 0.7em 0; }}
        .content li {{ margin: 0.3em 0; }}
        .content blockquote {{ margin: 0.9em 0; padding: 0.6em 0.9em; border-left: 4px solid #6366f1; background: #eef2ff; color: #334155; border-radius: 8px; }}
        .content code {{ background: #f1f5f9; color: #0f172a; padding: 0.12em 0.35em; border-radius: 6px; font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 0.92em; }}
        .content pre {{ background: #0f172a; color: #e2e8f0; padding: 12px 14px; border-radius: 10px; overflow-x: auto; line-height: 1.5; }}
        .content pre code {{ background: transparent; color: inherit; padding: 0; }}
        .content table {{ width: 100%; border-collapse: collapse; margin: 1em 0; font-size: 13px; }}
        .content th, .content td {{ border: 1px solid #e2e8f0; padding: 8px 10px; text-align: left; vertical-align: top; }}
        .content th {{ background: #f8fafc; font-weight: 600; }}
        .content a {{ color: #4f46e5; text-decoration: none; }}
        .content a:hover {{ text-decoration: underline; }}
  </style>
</head>
<body>
  <div class=\"wrap\">
    <div class=\"card\">
      <div class=\"head\">Document Preview</div>
      <div class=\"meta\">{escaped_title}</div>
            <article id=\"preview-content\" class=\"content\"></article>
    </div>
  </div>
    <script src=\"https://cdn.jsdelivr.net/npm/marked/marked.min.js\"></script>
    <script src=\"https://cdn.jsdelivr.net/npm/dompurify@3.1.6/dist/purify.min.js\"></script>
    <script>
        (function () {{
            const markdownText = {markdown_text_json};
            const contentEl = document.getElementById('preview-content');

            if (!contentEl) return;

            if (!window.marked) {{
                contentEl.textContent = markdownText || '';
                return;
            }}

            marked.setOptions({{
                gfm: true,
                breaks: true,
                headerIds: false,
                mangle: false
            }});

            const rawHtml = marked.parse(markdownText || '');
            const safeHtml = window.DOMPurify
                ? DOMPurify.sanitize(rawHtml, {{ USE_PROFILES: {{ html: true }} }})
                : rawHtml;

            contentEl.innerHTML = safeHtml;
        }})();
    </script>
</body>
</html>"""

            return HttpResponse(html_doc, content_type="text/html; charset=utf-8")

        except Exception as exc:
            error_msg = str(exc)
            error_trace = traceback.format_exc()
            logger.error(f"Text preview error: {error_msg}\n{error_trace}")
            return Response(
                {"error": "Internal server error", "message": error_msg},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=False, methods=["get"])
    def stats(self, request):
        """
        Get statistics about tenders.

        GET /api/tenders/stats/
        """
        try:
            total = TenderSchema.objects.count()
            active = TenderSchema.objects.filter(status="active").count()
            by_state = (
                TenderSchema.objects.values("state")
                .annotate(count=Count("id"))
                .order_by("-count")[:10]
            )

            return Response(
                {
                    "total_tenders": total,
                    "active_tenders": active,
                    "inactive_tenders": total - active,
                    "top_states": list(by_state),
                },
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            logger.error(f"Stats error: {exc}")
            return Response(
                {"error": "Internal server error", "message": str(exc)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @action(detail=False, methods=["post"], permission_classes=[IsAuthenticated])
    def export_excel(self, request):
        """
        Export selected tenders to Excel file.

        POST /api/tenders/export_excel/
        Body: {"tender_ids": ["TNDR-1001", "TNDR-1002", ...]}
        """
        try:
            tender_ids = request.data.get("tender_ids", [])

            if not tender_ids:
                return Response(
                    {"error": "No tender IDs provided"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Fetch tenders by tender_id
            tenders = TenderSchema.objects.filter(tender_id__in=tender_ids).order_by(
                "created_at"
            )

            if not tenders.exists():
                return Response(
                    {"error": "No tenders found for the provided IDs"},
                    status=status.HTTP_404_NOT_FOUND,
                )

            # Create Excel workbook
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Tenders Export"

            # Define column headers
            headers = [
                "S.No.",
                "Status",
                "Key next step",
                "Owner",
                "Tender Finding Date",
                "Bid Submission Date",
                "Bid Submission Time",
                "Issuing Body",
                "Product",
                "Tender Description",
                "EMD Value",
                "Tender Value",
                "Tender Value in Cr.",
                "Value Derived through EMD(Y/N)",
                "MSME Exemption",
                "Years of Experience",
                "Past Performance Value/Quantity",
                "OEM Collaboration (Y/N)",
                "Data Points from OEM",
                "Minimum Turnover",
                "Profitability of the Bidder",
                "Any Other Financial Criteria",
                "Cash Rich (Y/N)",
                "Pre-Bid meeting details (Venue& Date)",
                "Delivery Timeline",
                "Past OEM / Pre-Existing Partner (from Mayank)",
                "Existing Supply Chain (Y/N)",
                "Tender Portal",
                "Location of Delivery",
                "Payment Terms",
                "MII Preference (Make in India)",
                "Document Requirements",
                "Supply",
                "Maintenance",
                "Installation",
                "Service",
            ]

            # Add headers with styling
            ws.append(headers)
            for cell in ws[1]:
                cell.font = Font(bold=True)
                cell.alignment = Alignment(
                    horizontal="center", vertical="center", wrap_text=True
                )

            # Add tender data rows
            for idx, tender in enumerate(tenders, start=1):
                # Helper functions
                def fmt_date(dt):
                    # return 06-jan-26
                    return dt.strftime("%d-%b-%y") if dt else ""

                def fmt_time(dt):
                    return dt.strftime("%H:%M") if dt else ""

                def fmt_bool(val):
                    if val is True:
                        return "Yes"
                    elif val is False:
                        return "No"
                    return ""

                def fmt_value(val):
                    return val if val not in [None, ""] else ""

                def calc_cr(value_str):
                    """Convert tender value to Crores"""
                    try:
                        if value_str:
                            val = float(str(value_str).replace(",", ""))
                            return round(val / 10000000, 2)  # Convert to Crores
                    except (ValueError, TypeError):
                        pass
                    return ""

                row = [
                    idx,  # S.No.
                    fmt_value(tender.status),  # Status
                    tender.created_by.username if tender.created_by else "",  # Owner
                    fmt_date(tender.opening_date),  # Tender Finding Date (opening_date)
                    fmt_date(tender.closing_date),  # Bid Submission Date
                    fmt_time(tender.closing_date),  # Bid Submission Time
                    fmt_value(tender.issuing_body),  # Issuing Body
                    fmt_value(tender.title),  # Product (using title)
                    fmt_value(tender.description),  # Tender Description
                    fmt_value(tender.emd_value),  # EMD Value
                    fmt_value(tender.tender_value),  # Tender Value
                    calc_cr(tender.tender_value),  # Tender Value in Cr.
                    fmt_bool(
                        tender.value_derived_through_emd
                    ),  # Value Derived through EMD(Y/N)
                    fmt_bool(tender.msme_startup_exemption),  # MSME Exemption
                    fmt_value(tender.year_of_experience),  # Years of Experience
                    fmt_value(
                        tender.past_performance
                    ),  # Past Performance Value/Quantity
                    fmt_bool(tender.oem_collaboration),  # OEM Collaboration (Y/N)
                    fmt_value(tender.data_points_oem),  # Data Points from OEM
                    fmt_value(tender.minimum_turnover),  # Minimum Turnover
                    fmt_value(
                        tender.profitability_bidder
                    ),  # Profitability of the Bidder
                    fmt_value(
                        tender.other_financial_criteria
                    ),  # Any Other Financial Criteria
                    fmt_bool(tender.cash_rich),  # Cash Rich (Y/N)
                    fmt_value(
                        tender.pre_bid_meeting_details
                    ),  # Pre-Bid meeting details
                    fmt_value(tender.delivery_timeline),  # Delivery Timeline
                    fmt_value(tender.source_portal),  # Tender Portal
                    fmt_value(tender.location_of_delivery),  # Location of Delivery
                    fmt_value(tender.payment_terms),  # Payment Terms
                    fmt_bool(tender.mii_preference),  # MII Preference
                    fmt_value(tender.documents_required),  # Document Requirements
                    fmt_value(tender.supply),  # Supply
                    fmt_value(tender.maintainance),  # Maintenance
                    fmt_value(tender.installation),  # Installation
                    fmt_value(tender.service),  # Service
                ]

                ws.append(row)

            # Auto-adjust column widths
            for column in ws.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except (AttributeError, TypeError):
                        pass
                adjusted_width = min(max_length + 2, 50)  # Cap at 50
                ws.column_dimensions[column_letter].width = adjusted_width

            # Generate response
            response = HttpResponse(
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
            filename = f"tenders_export_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
            response["Content-Disposition"] = f'attachment; filename="{filename}"'
            wb.save(response)

            logger.info(
                f"Exported {tenders.count()} tenders to Excel by user {request.user.username}"
            )
            return response

        except Exception as exc:
            error_msg = str(exc)
            error_trace = traceback.format_exc()
            logger.error(f"Export Excel error: {error_msg}\n{error_trace}")
            return Response(
                {"error": "Internal server error", "message": error_msg},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
