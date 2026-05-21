# Periya-Kompany

**Industrial AI Datasheet Intelligence System**

Turn raw industrial PDF datasheets into clean, structured JSON — model numbers intact, tables preserved, ready for RAG and recommendation pipelines.

```
PDF Datasheet  →  6-Stage Pipeline  →  UnifiedDocument JSON
                  (CID-safe routing)     (zero corruption)
```

> **Phase 1 (active):** PDF ingestion pipeline → `UnifiedDocument`
> **Phases 2–9 (scaffolded):** Extraction · Normalisation · HITL · Storage · Calc Engine · Recommendation · RAG · Agents

---

## The Problem This Solves

Industrial camera and sensor datasheets from Chinese OEMs use **CID composite fonts** (`SourceHanSansSC`, `SimHei`) with private glyph encodings. Standard parsers can't decode them, so model numbers like `TPL-1234GV` come out as `TPL���GV`.

The tricky part: PyMuPDF silently hides this — scanning extracted text always looks clean. The corruption only surfaces after Docling processes the file and can't map the CID-encoded glyphs.

This system detects the problem **before extraction** by inspecting the PDF font table structurally (`page.get_fonts()`), then routes affected pages to Mistral's vision OCR which renders pages as images and bypasses the font encoding entirely.

---

## Quickstart

### Automated Bootstrap

```bash
# Windows
.\scripts\bootstrap.ps1

# Linux / macOS / WSL
./scripts/bootstrap.sh
```

### Manual Setup

```bash
pip install -r requirements.txt

# Optional: OCR support
pip install -r requirements-ocr.txt

# Optional: API server
pip install -r requirements-api.txt

cp .env.example .env
# Edit .env — add MISTRAL_API_KEY if you have one

python -m ingestion doctor       # verify environment
python -m ingestion ingest path/to/datasheet.pdf
```

---

## Pipeline Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Ingestion Pipeline                            │
│                                                                      │
│  ┌──────────┐   ┌──────────┐   ┌──────────┐   ┌──────────────────┐ │
│  │ Stage 1  │   │ Stage 2  │   │ Stage 3  │   │    Stage 4       │ │
│  │ Acquire  │ → │ Inspect  │ → │  Route   │ → │    Extract       │ │
│  │          │   │(PyMuPDF) │   │ (Rules)  │   │ Docling|OCR|     │ │
│  │RawDoc    │   │DocProfile│   │ExtPlan   │   │ Mistral|Hybrid   │ │
│  └──────────┘   └──────────┘   └──────────┘   └──────────────────┘ │
│                                                          │           │
│  ┌──────────────────────────┐   ┌──────────────────────────────┐   │
│  │       Stage 6            │   │          Stage 5             │   │
│  │      Unify               │ ← │     Structure Preserve       │   │
│  │  UnifiedDocument         │   │   StructuredDocument         │   │
│  │  JSON + MD + Trace       │   │   (page order, hierarchy)    │   │
│  └──────────────────────────┘   └──────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────────┘
```

### Stage Responsibilities

| Stage | Component | Input → Output | What It Does |
|-------|-----------|----------------|--------------|
| **1 — Acquire** | `PDFConnector` | path → `RawDocument` | Load PDF, compute SHA-256, record file size and MIME type |
| **2 — Inspect** | `PDFInspector` (PyMuPDF) | `RawDocument` → `DocumentProfile` | Detect text layer, count images, find table pages, **detect CID-font corruption via `page.get_fonts()`** |
| **3 — Route** | `ExtractionRouter` | `DocumentProfile` → `ExtractionPlan` | Apply 5-rule decision tree to select extraction strategy |
| **4 — Extract** | Extractor(s) + `ImageExtractor` | `RawDocument` + plan → `ExtractedContent` | Execute chosen strategy; dispatch per-page if needed |
| **5 — Structure** | Structure builder | `ExtractedContent` → `StructuredDocument` | Group blocks by page number, build section hierarchy |
| **6 — Unify** | `UnifiedDocument` builder | All → final artifact | Assemble lossless JSON + Markdown + timing trace |

---

## Routing Decision Tree

The router inspects `DocumentProfile` and picks one of five strategies:

```
Has text layer?
├─ NO  →  OCR  (PaddleOCR, all pages)
│
└─ YES
   │
   ├─ CID-font table corruption detected?
   │   ├─ MISTRAL_ENABLED=true  →  MISTRAL  (Mistral vision OCR, all pages)
   │   └─ MISTRAL_ENABLED=false →  DOCLING  + warning in trace
   │
   ├─ Body text quality < threshold (U+FFFD > 1.5%)?
   │   ├─ MISTRAL_ENABLED=true  →  MISTRAL
   │   └─ MISTRAL_ENABLED=false →  DOCLING  (degraded)
   │
   ├─ Mixed (text pages + image-only pages)?
   │   └─ HYBRID  (Docling for text pages, OCR for image-only pages)
   │
   └─ Clean native text  →  DOCLING  (full semantic pipeline)
```

**CID-font detection** — the key insight:
PyMuPDF never emits `U+FFFD` for CID-encoded glyphs (it silently drops them), so text-scanning inspectors always report a clean document. The fix is structural: inspect `page.get_fonts()` for `Type0`/`CIDFont` entries on pages that also have drawn table lines. Any such page will corrupt when Docling extracts it natively.

---

## CLI Reference

All commands run via `python -m ingestion <command>`:

```bash
# Full pipeline (most common)
python -m ingestion ingest datasheet.pdf

# Progressive sub-pipelines (for debugging)
python -m ingestion inspect datasheet.pdf    # Stage 1–2: DocumentProfile
python -m ingestion route   datasheet.pdf    # Stage 1–3: ExtractionPlan
python -m ingestion extract datasheet.pdf    # Stage 1–4: ExtractedContent

# Environment
python -m ingestion doctor                   # Check all deps and config
python -m ingestion validate-config          # Print resolved settings

# Flags for ingest / extract
  --output-dir /path/to/out        Override output directory
  --json-only                      Skip Markdown export
  --markdown-only                  Skip JSON export
  --disable-ocr                    Force Docling-only path
  --force-mistral                  Enable Mistral regardless of .env
  --disable-mistral                Disable Mistral regardless of .env
  --verbose, -v                    Set log level to DEBUG
  --config /path/to/.env           Override .env file
```

### Make Shortcuts

```bash
make ingest PDF=testpdfs/I-TEK\ Category\ V1.5\ \(1\).pdf
make inspect PDF=datasheet.pdf
make route PDF=datasheet.pdf
make doctor
make test
make lint
make api                           # FastAPI dev server on :8000
make clean                         # Remove outputs/ and __pycache__
```

---

## Diagnosing a PDF (Before Running the Pipeline)

The `scripts/diagnose_pdf.py` tool audits a PDF in seconds without running any extraction:

```bash
python scripts/diagnose_pdf.py "testpdfs/I-TEK Category V1.5 (1).pdf"
```

Example output for a corrupt industrial datasheet:

```
====================================================
PDF DIAGNOSIS: I-TEK Category V1.5 (1).pdf
====================================================

Pages : 38        Size: 18.2 MB

BODY TEXT (PyMuPDF get_text)
  Total chars    : 89,431
  U+FFFD chars   : 0   (PyMuPDF silently hides CID corruption)
  Scanned pages  : none

CID-FONT TABLE CORRUPTION
  Table pages         : 36
  CID-corrupt pages   : 34  (89.5% of doc)
  Fonts detected      : SourceHanSansSC, SimHei  [Type0 / CIDFont]
  WARNING: Docling will produce U+FFFD in every CID-encoded table cell.

MEMORY (Docling full-doc estimate)
  Avg images/page         : 2.1
  Peak estimate           : ~3.6 GB
  Recommended chunk size  : DOCLING_PAGE_CHUNK_SIZE=5

ROUTING PREDICTION
  -> MISTRAL  (CID-font table corruption detected)
     Required: MISTRAL_ENABLED=true + MISTRAL_API_KEY in .env
```

Use this to understand the document before committing to a full pipeline run.

---

## Output Structure

```
ingestion/outputs/
├── json/
│   └── <doc_id>.json          Full UnifiedDocument (machine-readable)
├── markdown/
│   └── <doc_id>.md            Human-readable debug view
├── traces/
│   └── <doc_id>.trace.json    Per-stage timing and routing notes
├── failed/
│   └── <doc_id>.error.json    Error info when pipeline fails
└── debug/                     Reserved for intermediate artifacts
```

### UnifiedDocument JSON Schema (abbreviated)

```json
{
  "document_id": "uuid",
  "schema_version": "1.0.0",
  "created_at": "ISO-8601",
  "metadata": {
    "filename": "I-TEK Category V1.5 (1).pdf",
    "file_size_bytes": 19089408,
    "checksum_sha256": "..."
  },
  "profile": {
    "has_text_layer": true,
    "is_scanned": false,
    "page_count": 38,
    "text_quality_score": 0.107,
    "contains_corrupted_text": true,
    "replacement_char_ratio": 0.895,
    "estimated_table_density": 0.947
  },
  "pages": [
    {
      "page_number": 1,
      "text_blocks": [ ... ],
      "tables": [ ... ],
      "images": [ ... ],
      "raw_text": "..."
    }
  ],
  "tables": [ ... ],
  "processing_trace": [
    { "stage": "acquire",  "status": "success", "duration_ms": 12 },
    { "stage": "inspect",  "status": "success", "duration_ms": 843, "notes": "CID-font corruption: 34/36 table pages" },
    { "stage": "route",    "status": "success", "duration_ms": 1,   "notes": "strategy=MISTRAL" },
    { "stage": "extract",  "status": "success", "duration_ms": 94210 },
    { "stage": "structure","status": "success", "duration_ms": 156 },
    { "stage": "unify",    "status": "success", "duration_ms": 88 }
  ]
}
```

---

## Verifying Output Quality

After a pipeline run, check the latest output for corruption:

```bash
python -c "
import json, glob, os
files = sorted(glob.glob('ingestion/outputs/json/*.json'), key=os.path.getmtime)
data = json.load(open(files[-1], encoding='utf-8'))
raw = data.get('raw_text', '')
fffd = raw.count(chr(0xFFFD))
tables = data.get('tables', [])
print(f'Strategy : {data[\"profile\"].get(\"extraction_strategy\")}')
print(f'U+FFFD   : {fffd}  (target: 0 for Mistral runs)')
print(f'Tables   : {len(tables)} extracted')
for t in tables[:3]:
    for row in (t.get(\"rows\") or t.get(\"data\") or [])[:2]:
        print(\" | \".join(str(c) for c in row[:5]))
"
```

**Pass criteria:** `U+FFFD = 0`, model numbers like `TPL-1234GV` appear intact in table rows.

---

## Configuration

All settings via environment variables or `.env` (copy from `.env.example`):

### Core

| Key | Default | Description |
|-----|---------|-------------|
| `OUTPUT_DIR` | `ingestion/outputs` | Root for all output artifacts |
| `LOG_LEVEL` | `INFO` | `DEBUG` / `INFO` / `WARNING` / `ERROR` |
| `MAX_PDF_SIZE_MB` | `100` | Reject PDFs larger than this |

### Docling

| Key | Default | Description |
|-----|---------|-------------|
| `DOCLING_PAGE_CHUNK_SIZE` | `5` | Pages processed per Docling call — **keep ≤5 for image-heavy docs** to prevent OOM |
| `DOCLING_TABLES_ENABLED` | `true` | Enable Docling's table structure recognition |

### OCR (PaddleOCR)

| Key | Default | Description |
|-----|---------|-------------|
| `OCR_ENABLED` | `true` | Allow OCR routing path |
| `OCR_RENDER_SCALE` | `2.0` | Page render zoom (higher = better quality, more RAM) |
| `OCR_USE_GPU` | `false` | Enable GPU acceleration for PaddleOCR |

### Mistral

| Key | Default | Description |
|-----|---------|-------------|
| `MISTRAL_ENABLED` | `false` | Enable Mistral OCR API routing |
| `MISTRAL_API_KEY` | — | Required when `MISTRAL_ENABLED=true` |
| `MISTRAL_MODEL` | `mistral-ocr-latest` | Mistral model ID |

### Routing Thresholds

| Key | Default | Description |
|-----|---------|-------------|
| `TEXT_QUALITY_THRESHOLD` | `0.70` | Quality score below this triggers Mistral routing |
| `REPLACEMENT_CHAR_THRESHOLD` | `0.015` | U+FFFD ratio above this triggers Mistral routing |

> For bilingual Chinese/English datasheets, `TEXT_QUALITY_THRESHOLD=0.75` is recommended.

Full reference: [docs/CONFIGURATION.md](docs/CONFIGURATION.md)

---

## Memory Management

Docling holds the full `ConversionResult` in memory until `convert()` returns. For image-heavy industrial PDFs this peaks at 3–5 GB for a 38-page document.

**Fix:** `DOCLING_PAGE_CHUNK_SIZE=5` processes 5 pages per call and releases memory between chunks. This is set in `.env` by default and is the reason the pipeline can handle large datasheets without crashing.

```
38-page doc, 2.1 avg images/page:
  Full doc (chunk=38): ~14 GB peak  → OOM crash
  Chunk size 5       :  ~3.6 GB peak  → runs fine
```

Run `python scripts/diagnose_pdf.py file.pdf` for a per-document memory estimate and chunk size recommendation.

---

## REST API

```bash
pip install -r requirements-api.txt
uvicorn api.main:app --reload
# → http://localhost:8000/docs
```

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/ingest` | Full pipeline, returns `UnifiedDocument` |
| `POST` | `/inspect` | Stage 1–2, returns `DocumentProfile` |
| `POST` | `/route` | Stage 1–3, returns `ExtractionPlan` |
| `POST` | `/validate` | Validate a PDF without extracting |
| `GET` | `/health` | System health check |
| `GET` | `/config` | Resolved configuration snapshot |

---

## Project Layout

```
Agentic_Aut0mator/
├── ingestion/               Phase 1 — Active
│   ├── cli/                 Typer CLI entry point
│   ├── config/              Settings (Pydantic) + compile-time defaults
│   ├── connectors/          Stage 1: PDF acquisition
│   ├── inspectors/          Stage 2: PyMuPDF structural analysis
│   ├── routers/             Stage 3: Strategy selection
│   ├── extractors/          Stage 4: Docling / OCR / Mistral / Image
│   ├── models/              Pydantic models for each pipeline stage
│   ├── pipelines/           Orchestrator
│   ├── health/              Doctor utility
│   ├── utils/               Logging, file I/O helpers
│   ├── tests/               Unit tests
│   └── outputs/             Runtime artifacts (git-ignored)
│
├── extraction/              Phase 2 — Stub (parameter extraction)
├── transform/               Phase 3 — Stub (normalisation, unit conversion)
├── hitl/                    Phase 4 — Stub + models (human review workflow)
├── storage/                 Phase 5 — Stub (Postgres / Vector / Search)
├── calculation/             Phase 6 — Stub (FoV, depth, compatibility)
├── recommendation/          Phase 7 — Stub (ranking, trade-off comparison)
├── rag/                     Phase 8 — Stub (retrieval, conversational interface)
├── agents/                  Phase 9 — Stub (planner, tool-caller)
│
├── api/                     FastAPI scaffold
├── scripts/                 Bootstrap + diagnose_pdf.py + batch runner
├── docs/                    Architecture, configuration, pipeline flow guides
├── testpdfs/                Sample datasheets for testing
├── .env.example             Configuration template
├── Makefile                 Development shortcuts
├── requirements.txt         Core dependencies
├── requirements-ocr.txt     PaddleOCR dependencies
└── requirements-api.txt     FastAPI dependencies
```

---

## Phase Roadmap

```
P1  Ingestion          ██████████  Active
P2  Extraction         ░░░░░░░░░░  Stub — parameter extraction from UnifiedDocument
P3  Normalisation      ░░░░░░░░░░  Stub — unit conversion, schema mapping
P4  HITL               ░░░░░░░░░░  Stub — human review + approval workflow
P5  Storage            ░░░░░░░░░░  Stub — Postgres + vector DB + search index
P6  Calc Engine        ░░░░░░░░░░  Stub — FoV, depth-of-field, compatibility checks
P7  Recommendation     ░░░░░░░░░░  Stub — ranked results with explanations
P8  RAG                ░░░░░░░░░░  Stub — conversational datasheet assistant
P9  Agents             ░░░░░░░░░░  Stub — multi-step reasoning, tool-calling
```

Phase interfaces (abstract base classes, request/response models) are already in place so P1 output contracts are stable.

---

## Architecture Principles

1. **PyMuPDF is inspection-only.** Never used for content understanding — only structural analysis (font types, drawing segments, image presence).
2. **Docling is semantic-only.** Never runs on scanned PDFs or CID-corrupted pages.
3. **OCR is router-controlled.** `OCR_ENABLED=false` disables the path globally; the router never bypasses this.
4. **UnifiedDocument is lossless.** Nothing is dropped from the extraction output. Engineering-specific fields (field-of-view, frame rate, pixel size) are Phase 2 concerns.
5. **Stage isolation.** Stages only import their declared input/output models — no downstream imports.
6. **Dependency injection.** All collaborators are constructor-injectable for clean testing without mocks.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/PIPELINE_FLOW.md](docs/PIPELINE_FLOW.md) for the full design.

---

## Development

```bash
# Run tests
pytest ingestion/tests/ -v
make test

# Lint
make lint

# Run on a single PDF end-to-end
python -m ingestion ingest testpdfs/Resume_AravindaKannanKS.pdf --verbose

# Debug routing decision only (fast, no extraction)
python -m ingestion route "testpdfs/I-TEK Category V1.5 (1).pdf" --verbose
```

See [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) for test patterns, DI usage, adding extractors, and adding CLI commands.

---

## Requirements

- **Python** 3.11+
- **PyMuPDF** ≥ 1.23.0
- **Docling** ≥ 2.0.0
- **Pydantic** ≥ 2.0.0
- **Typer** ≥ 0.12.0 + **Rich** ≥ 13.0.0
- **Pandas** ≥ 2.0.0
- Optional: **PaddleOCR** (OCR path), **FastAPI + Uvicorn** (API server)
- **Mistral API key** (for CID-font corrupted industrial datasheets)
