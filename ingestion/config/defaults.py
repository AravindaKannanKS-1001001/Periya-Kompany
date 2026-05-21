"""
Compile-time defaults for every config field.
Imported by settings.py as the source of truth for default values,
so they live in one place and don't drift between the settings model
and documentation.

CHANGES vs original:
  - DOCLING_PAGE_CHUNK_SIZE: 0 → 5
      Processes 5 pages per Docling convert() call instead of the whole PDF
      at once. Each ConversionResult (which holds rasterized page bitmaps and
      layout tensors) is dereferenced and GC'd before the next chunk.
      This is the primary fix for std::bad_alloc on image-heavy industrial PDFs.
      Cost: negligible — Docling's startup overhead is amortised across chunks.

  - TEXT_QUALITY_THRESHOLD: 0.75 → 0.70
      Slightly relaxed so normal bilingual datasheets (Chinese+English with
      mixed CJK text) don't get misrouted. The table-cell corruption check in
      PDFInspector now handles CID-font table corruption independently.

  - REPLACEMENT_CHAR_THRESHOLD: 0.03 → 0.015
      Tightened because compute_text_quality() now correctly counts U+FFFD
      (not ASCII "?"). 1.5% U+FFFD in body text is already a meaningful signal.
"""

from pathlib import Path

OUTPUT_DIR = Path("ingestion/outputs")
LOG_LEVEL = "INFO"
LOG_FILE: Path | None = None
STRUCTURED_LOGGING = False

OCR_ENABLED = True
OCR_LANG = "en"
OCR_USE_GPU = False
OCR_RENDER_SCALE = 2.0

DOCLING_ENABLE_TABLES = True
DOCLING_LAYOUT_BATCH_SIZE = 1    # pages per layout-model inference batch
DOCLING_TABLE_BATCH_SIZE = 1     # pages per table-model inference batch
DOCLING_QUEUE_MAX_SIZE = 4       # max pages buffered in inter-stage queues
DOCLING_PAGE_CHUNK_SIZE = 5      # ← was 0; chunk extraction prevents bad_alloc
DOCLING_FORCE_BACKEND_TEXT = False

MAX_PDF_SIZE_MB = 100
SAVE_JSON = True
SAVE_MARKDOWN = True
ENABLE_TABLE_FALLBACK = True
ENABLE_IMAGE_EXTRACTION = True

# Mistral OCR (optional — for corrupted native-text PDFs)
MISTRAL_ENABLED = False
MISTRAL_API_KEY: str | None = None
MISTRAL_MODEL = "mistral-ocr-latest"

# Text quality thresholds (used by router to detect corrupted PDFs)
TEXT_QUALITY_THRESHOLD = 0.70        # ← was 0.75; slightly relaxed for bilingual docs
REPLACEMENT_CHAR_THRESHOLD = 0.015   # ← was 0.03; tighter now that we count real U+FFFD
