# Pipeline Flow — Phase 1

## Data flow

```
path/to/datasheet.pdf
        │
        ▼
┌───────────────────┐
│  Stage 1          │  PDFConnector
│  Acquisition      │  → checksum, file size, MIME type
└────────┬──────────┘  → RawDocument
         │
         ▼
┌───────────────────┐
│  Stage 2          │  PDFInspector (PyMuPDF ONLY)
│  Inspection       │  → text layer detection
└────────┬──────────┘  → image count, table heuristic
         │              → DocumentProfile
         ▼
┌───────────────────┐
│  Stage 3          │  ExtractionRouter
│  Routing          │  → DOCLING / OCR / HYBRID decision
└────────┬──────────┘  → ExtractionPlan
         │
         ├─── DOCLING ────▶ DoclingExtractor (semantic parsing)
         ├─── OCR ─────────▶ OCRExtractor (PaddleOCR)
         └─── HYBRID ──────▶ both, merged with reading-order heuristic
         │
         ▼
┌───────────────────┐
│  Stage 4          │  + ImageExtractor (PyMuPDF metadata)
│  Extraction       │  + TableExtractor (optional fallback)
└────────┬──────────┘  → ExtractedContent
         │
         ▼
┌───────────────────┐
│  Stage 5          │  Structure preserver
│  Structure        │  → page grouping, section hierarchy
└────────┬──────────┘  → StructuredDocument
         │
         ▼
┌───────────────────┐
│  Stage 6          │  UnifiedDocument builder
│  Unification      │  → lossless artifact with full audit trail
└────────┬──────────┘  → UnifiedDocument
         │
         ├──▶ outputs/json/<id>.json
         ├──▶ outputs/markdown/<id>.md
         └──▶ outputs/traces/<id>.trace.json
```

## Routing decision tree

```
PDF
 │
 ├── no text layer detected?
 │     └── YES → OCR (all pages)
 │
 ├── is_scanned (no text + has images)?
 │     └── YES → OCR (all pages)
 │
 ├── requires_ocr (sparse text + image-heavy)?
 │     └── YES → HYBRID (Docling + selective OCR)
 │
 └── native text PDF
       └── DOCLING only
```

## Hybrid merge reading order

Blocks from Docling (text pages) and OCR (image pages) are merged using:

```
sort key = (page_number, column_band, y0, x0)
```

where `column_band = int(bbox.x0 / 200)` — groups content into 200pt-wide
horizontal bands, preserving left-to-right reading order in multi-column layouts.

## UnifiedDocument schema

The final artifact is intentionally lossless and wide. Future phases cherry-pick
what they need — nothing is stripped here.

```json
{
  "document_id": "uuid4",
  "schema_version": "1.0.0",
  "metadata": { "filename", "source_path", "checksum_sha256", ... },
  "profile":   { "page_count", "has_text_layer", "extraction_strategy", ... },
  "pages":     [{ "page_number", "text_blocks", "tables", "images", "raw_text" }],
  "raw_text":  "full document text",
  "tables":    [...],
  "images":    [...],
  "processing_trace": [{ "stage", "status", "duration_ms", "notes" }]
}
```
