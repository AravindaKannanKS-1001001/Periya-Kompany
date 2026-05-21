# Development Guide

## Prerequisites

- Python 3.11+
- pip or uv
- Git

## Setup

```bash
# Windows
.\scripts\bootstrap.ps1

# Linux / macOS / WSL
chmod +x scripts/bootstrap.sh
./scripts/bootstrap.sh

# Manual
pip install -e ".[dev]"
cp .env.example .env
```

## Running

```bash
# Full pipeline
python -m ingestion ingest datasheet.pdf

# Inspect only (no extraction)
python -m ingestion inspect datasheet.pdf

# Route only (see which strategy would be used)
python -m ingestion route datasheet.pdf

# Health check
python -m ingestion doctor

# Config check
python -m ingestion validate-config

# API server
uvicorn api.main:app --reload
```

## Testing

```bash
pytest ingestion/tests/ -v
pytest ingestion/tests/ -v --cov=ingestion --cov-report=term-missing
```

## Dependency injection in tests

```python
from unittest.mock import MagicMock
from ingestion.pipelines.ingestion_pipeline import IngestionPipeline

mock_docling = MagicMock()
mock_docling.extract.return_value = ExtractedContent(document_id="x", ...)

pipeline = IngestionPipeline(docling_extractor=mock_docling)
unified = pipeline.run("test.pdf")
```

## Adding a new extractor

1. Create `ingestion/extractors/my_extractor.py`
2. Implement `extract(raw_doc: RawDocument) -> ExtractedContent`
3. Add it to `IngestionPipeline.__init__` as an optional kwarg
4. Add a routing case in `_extract()`

## Adding a new CLI command

```python
# ingestion/cli/main.py
@app.command()
def my_command(pdf: Path = typer.Argument(...)):
    ...
```

## Project layout

```
ingestion/          Phase 1 — ingestion pipeline (ACTIVE)
extraction/         Phase 2 — parameter extraction (STUBS)
transform/          Phase 3 — normalisation (STUBS)
hitl/               Phase 4 — human review (STUBS)
storage/            Phase 5 — data stores (STUBS)
calculation/        Phase 6 — calc engine (STUBS)
recommendation/     Phase 7 — ranking (STUBS)
rag/                Phase 8 — RAG assistant (STUBS)
agents/             Phase 9 — agentic layer (STUBS)
api/                FastAPI scaffold
scripts/            Bootstrap and helper scripts
docs/               Documentation
```
