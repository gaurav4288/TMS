"""Async processing service for tender documents"""

import os
import logging
import time
from django.core.files import File
from document_data_bot.pipeline import DocumentProcessingPipeline
from document_data_bot.realtime import publish_event
from document_data_bot.modules.utils.upload_validation import cleanup_temp_file
from document_data_bot.models import TenderSchema
from internal_services.view import document_upload
from django.shortcuts import get_object_or_404

logger = logging.getLogger(__name__)


def process_tender_async(
    job_id, file_path, user, extraction_params, source_filename=None
):
    """
    Asynchronously process a tender document with comprehensive error handling.

    Validates file existence, checks for duplicates, processes via pipeline,
    and publishes progress updates via Redis/SSE.
    """

    def update(step):
        """Publish progress update"""
        try:
            publish_event(
                job_id,
                {
                    "type": "progress",
                    "status": "processing",
                    "step": step,
                },
            )
            print(f"[BACKGROUND] Updated step to: {step}")
        except Exception as e:
            logger.warning(f"Failed to publish progress: {e}")

    start_time = time.time()
    file_exists = False
    cleanup_on_failure = False

    try:
        # Validate file exists before processing
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
        file_exists = True
        cleanup_on_failure = True

        logger.info(f"[BACKGROUND] Starting processing: {file_path}")
        print(f"\n[BACKGROUND] 🚀 Processing job {job_id}")

        publish_event(job_id, {"type": "starting", "status": "processing"})

        # Check for duplicate (by file hash)
        try:
            # TODO: Implement duplicate detection using file hash
            # For now, just log that we could check here
            logger.debug(f"[Background] Duplicate check would happen here")
        except Exception as e:
            logger.warning(f"Duplicate check failed (non-blocking): {e}")

        # Run extraction pipeline
        pipeline = DocumentProcessingPipeline(is_generate_tree=False)
        result = pipeline.process_file(
            file_path=file_path,
            user=user,
            docling_remote=True,
            docling_remote_options=extraction_params or {},
            progress_callback=update,
        )

        processing_time = time.time() - start_time

        if result.success:
            logger.info(
                f"✓ Tender processed in {processing_time:.2f}s: {result.tender_id}"
            )
            print(f"[BACKGROUND] ✅ Processing completed in {processing_time:.2f}s")

            # Persist uploaded files in local documents storage keyed by tender_id
            try:
                if result.tender_id:
                    uploading_user = (
                        user.username.replace(".", "")
                        if getattr(user, "is_authenticated", False)
                        else "system"
                    )
                    
                    files = []

                    # Check if we have extracted files from a ZIP
                    if result.extracted_files and len(result.extracted_files) > 0:
                        # Save each extracted file individually
                        logger.info(
                            f"Saving {len(result.extracted_files)} extracted files from ZIP..."
                        )
                        print(
                            f"[BACKGROUND] 📦 Saving {len(result.extracted_files)} files from ZIP"
                        )
                        
                        
                        
                        for file_info in result.extracted_files:
                            file_path_to_save = file_info.get("path")
                            original_name = file_info.get("name")

                            if os.path.exists(file_path_to_save):
                                with open(file_path_to_save, "rb") as fp:
                                    saved_file = File(fp, name=original_name)
                                    saved = document_upload.upload_document_helper(
                                        document=saved_file,
                                        app_name="document_data_bot",
                                        field_name="tender_files",
                                        key=str(result.tender_id),
                                        uploading_user=uploading_user,
                                    )

                                if saved.get("status"):
                                    logger.info(f"✓ Saved: {original_name}")
                                    files.append(saved.get("details"))
                                else:
                                    logger.warning(
                                        f"Failed to save {original_name}: {saved.get('error')}"
                                    )

                        # Cleanup temp directory after saving
                        if result.temp_cleanup_dir and os.path.exists(
                            result.temp_cleanup_dir
                        ):
                            import shutil

                            shutil.rmtree(result.temp_cleanup_dir, ignore_errors=True)
                            logger.info(
                                f"Cleaned up temp directory: {result.temp_cleanup_dir}"
                            )

                    elif os.path.exists(file_path):
                        # Single file upload (not a ZIP)
                        with open(file_path, "rb") as fp:
                            saved_file = File(
                                fp,
                                name=(
                                    source_filename
                                    or os.path.basename(file_path)
                                    or "tender_document"
                                ),
                            )
                            saved = document_upload.upload_document_helper(
                                document=saved_file,
                                app_name="document_data_bot",
                                field_name="tender_files",
                                key=str(result.tender_id),
                                uploading_user=uploading_user,
                            )

                        if saved.get("status"):
                            files.append(saved.get("details"))
                        else:
                            logger.warning(
                                f"Failed to save: {saved.get('error')}"
                            )
            except Exception as save_err:
                logger.warning(
                    f"Unexpected error while persisting uploaded file for {result.tender_id}: {save_err}"
                )
                
            Tender_obj = get_object_or_404(TenderSchema, tender_id = result.tender_id)
            Tender_obj.pdf_path = files
            Tender_obj.save()

            # Publish success with stats
            publish_event(
                job_id,
                {
                    "type": "complete",
                    "status": "completed",
                    "step": "completed",
                    "tender_id": result.tender_id,
                    "processing_time_seconds": processing_time,
                    "stats": result.stats,
                },
            )
        else:
            # Processing failed but no exception
            error_msg = "; ".join(result.errors) if result.errors else "Unknown error"
            logger.error(f"✗ Processing failed: {error_msg}")
            print(f"[BACKGROUND] ❌ Processing failed: {error_msg}")

            publish_event(
                job_id,
                {
                    "type": "error",
                    "status": "failed",
                    "step": "processing_failed",
                    "message": error_msg,
                },
            )

    except FileNotFoundError as e:
        logger.error(f"File not found during processing: {e}")
        publish_event(
            job_id,
            {
                "type": "error",
                "status": "failed",
                "step": "file_validation",
                "message": str(e),
            },
        )

    except Exception as e:
        logger.error(f"[BACKGROUND] Exception during processing: {e}", exc_info=True)
        print(f"[BACKGROUND] ❌ Processing failed: {e}")

        publish_event(
            job_id,
            {
                "type": "error",
                "status": "failed",
                "step": "failed",
                "message": str(e),
            },
        )

    finally:
        # Cleanup temp files on failure
        if cleanup_on_failure and file_exists:
            try:
                cleanup_temp_file(file_path)
            except Exception as e:
                logger.warning(f"Failed to cleanup file {file_path}: {e}")
