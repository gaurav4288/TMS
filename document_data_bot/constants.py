"""
Configuration constants for document_data_bot.
ChromaDB dependencies completely removed.
"""

import os
from pathlib import Path
from django.conf import settings
from langchain_community.document_loaders import (
    CSVLoader,
    PyMuPDFLoader,
    TextLoader,
    UnstructuredWordDocumentLoader,
)

# ============================================================================
# ENVIRONMENT CONFIGURATION
# ============================================================================


def get_env(key, default=None, cast=None):
    """Helper to get environment variables with casting"""
    value = settings.ENV(key, default=default)
    if cast and value is not None:
        try:
            return cast(value)
        except (ValueError, TypeError):
            return default
    return value


def to_bool(value):
    """Safe boolean caster for env/default values that may already be bool."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


# ============================================================================
# API LIMITS
# ============================================================================

DEFAULT_HEADLINES_API_LIMIT = 50
NUM_MESSAGES_API_LIMIT = 20
ALUA_BOT_USERNAME = settings.ENV("ALUA_BOT_USERNAME")

# ============================================================================
# DOCUMENT LOADERS
# ============================================================================

LOADER_MAPPING = {
    ".csv": (CSVLoader, {}),
    ".doc": (UnstructuredWordDocumentLoader, {}),
    ".docx": (UnstructuredWordDocumentLoader, {}),
    ".pdf": (PyMuPDFLoader, {}),
    ".txt": (TextLoader, {"encoding": "utf8"}),
}

# ============================================================================
# OLLAMA / LLM CONFIGURATION
# ============================================================================

OLLAMA_MODEL_NAME = settings.ENV("OLLAMA_MODEL_NAME")
EMBEDDINGS_MODEL_NAME = settings.ENV.str(
    "EMBEDDINGS_MODEL_NAME", default="nomic-embed-text"
)

# ============================================================================
# PATHS
# ============================================================================

BASE_DIR = getattr(settings, "BASE_DIR", Path(__file__).resolve().parent.parent)

# ============================================================================
# PDF PROCESSING
# ============================================================================

CHUNK_SIZE = 2000
CHUNK_OVERLAP = 200
MAX_PDF_SIZE_MB = 50
MAX_PDF_SIZE_BYTES = MAX_PDF_SIZE_MB * 1024 * 1024

# ============================================================================
# RECURSION SETTINGS
# ============================================================================

MAX_RECURSION_DEPTH = get_env("MAX_RECURSION_DEPTH", 1, int)
MAX_LINKS_PER_LEVEL = get_env("MAX_LINKS_PER_LEVEL", 3, int)
RECURSION_TIMEOUT_SECONDS = get_env("RECURSION_TIMEOUT_SECONDS", 300, int)
MAX_TOTAL_DOCS = get_env("MAX_TOTAL_DOCS", 30, int)
MAX_TOTAL_TEXT_SIZE = get_env("MAX_TOTAL_TEXT_SIZE", 50 * 1024 * 1024, int)  # 50MB

# ============================================================================
# EXTRACTION TUNING
# ============================================================================

PHASE1_HEAD_CHARS = 6000
LLM_CHUNK_SIZE = 8000
LLM_CHUNK_OVERLAP = 1000
MINDMAP_CHUNK_SIZE = 12000
MINDMAP_CHUNK_OVERLAP = 1200
MINDMAP_NUM_CTX = 16384
LLM_CHUNK_AVOID_SPLIT = True

# ============================================================================
# DOCLING CONFIGURATION
# ============================================================================

DOCLING_CLI = "docling"
DOCLING_TIMEOUT_SECONDS = get_env("DOCLING_TIMEOUT_SECONDS", None, int)
DOCLING_REMOTE_URL = settings.ENV.str(
    "DOCLING_REMOTE_URL", default="http://127.0.0.1:8081"
)

# Circuit breaker settings for remote Docling
DOCLING_CIRCUIT_FAILURE_THRESHOLD = 5
DOCLING_CIRCUIT_RECOVERY_TIMEOUT = 60

# ============================================================================
# DOCUMENT SECTION MARKERS
# ============================================================================

DOC_SECTION_PATTERN = r"(--(?:main|doc\d+)--)"
DOC_SECTION_MAIN_MARKER = "--main--"

# ============================================================================
# DIRECTORIES
# ============================================================================

DOWNLOAD_DIR = os.path.join(BASE_DIR, "media", "downloaded_docs")

SOURCE_DIRECTORY = os.path.join(BASE_DIR, "document_data_bot/context/raw_data/")
PROCESSED_DIRECTORY = os.path.join(
    BASE_DIR, "document_data_bot/context/processed_data/"
)

OUTPUT_MINDMAP_DIR = os.path.join(BASE_DIR, "output", "mindmaps")
OUTPUT_DBJSON_DIR = os.path.join(BASE_DIR, "output", "dbjson")

# Create directories if they don't exist
for directory in [
    SOURCE_DIRECTORY,
    PROCESSED_DIRECTORY,
    OUTPUT_MINDMAP_DIR,
    OUTPUT_DBJSON_DIR,
]:
    os.makedirs(directory, exist_ok=True)

# ============================================================================
# DEBUGGING
# ============================================================================

JSON_PARSE_DUMP_ON_FAILURE = get_env("JSON_PARSE_DUMP_ON_FAILURE", False, to_bool)
JSON_PARSE_DUMP_DIR = os.path.join(BASE_DIR, "output", "llm_parse_failures")

# ============================================================================
# DATABASE
# ============================================================================

TENDER_DB_PATH = "tenders.db"
PINCODE_LENGTH = 6

# ============================================================================
# CACHING CONFIGURATION
# ============================================================================

CACHE_ENABLED = get_env("CACHE_ENABLED", True, to_bool)
CACHE_TTL_SECONDS = get_env("CACHE_TTL_SECONDS", 3600, int)  # 1 hour
EXTRACTION_CACHE_PREFIX = "tender_extraction:"

# Unnecessary Hindi words/phrases to filter out during text extraction
UNNECESSARY_HINDI_WORDS = [
    "नमस्ते",
    "धन्यवाद",
    "कृपया",
    "श्रीमान",
    "महोदय",
    "आदरणीय",
    "विषय",
    "दिनांक",
    "संदर्भ",
    "अंत में",
    "आदि",
    "इत्यादि",
    "परिणामस्वरूप",
    "तदनुसार",
    "उक्त",
    "निम्नलिखित",
    "संक्षेप में",
    "विस्तार से",
    "आवश्यक",
    "अनावश्यक",
    "प्रार्थना",
    "निवेदन",
    "पत्र",
    "आदेश",
    "निर्देश",
    "सूचना",
    "घोषणा",
    "अधिसूचना",
    "विज्ञापन",
    "सेवा में",
    "सादर",
    "सम्मानपूर्वक",
    "भवदीय",
    "आपका",
    "हमारा",
    "उनका",
    "इसका",
    "उसका",
    "जिसका",
    "कौन सा",
    "क्या",
    "कैसे",
    "कब",
    "कहाँ",
    "क्यों",
    "कौन",
    "यह",
    "वह",
    "ये",
    "वे",
    "कोई",
    "सब",
    "सभी",
    "कुछ",
    "बहुत",
    "थोड़ा",
    "ज्यादा",
    "कम",
    "अच्छा",
    "बुरा",
    "सही",
    "गलत",
    "ठीक",
    "नहीं",
    "हाँ",
    "ना",
    "जी",
    "हो",
    "है",
    "हैं",
    "था",
    "थे",
    "होगा",
    "होंगे",
    "कर",
    "करो",
    "करें",
    "किया",
    "की",
    "किए",
    "करता",
    "करती",
    "करते",
    "करना",
    "करनी",
    "करने",
    "करेगा",
    "करेगी",
    "करेंगे",
    "करे",
    "होना",
    "होनी",
    "होने",
    "हुआ",
    "हुई",
    "हुए",
    "होता",
    "होती",
    "होते",
]
