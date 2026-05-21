# Configuration Reference

All settings are read from environment variables or a `.env` file in the project root.

Priority order: **Environment variables** > **.env file** > **compile-time defaults**

---

## Quick setup

```bash
cp .env.example .env
# Edit .env as needed
python -m ingestion validate-config
```

---

## All settings

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `OUTPUT_DIR` | Path | `ingestion/outputs` | Root directory for all pipeline outputs |
| `SAVE_JSON` | bool | `true` | Save JSON artifact per document |
| `SAVE_MARKDOWN` | bool | `true` | Save Markdown artifact per document |
| `LOG_LEVEL` | str | `INFO` | Logging level: DEBUG / INFO / WARNING / ERROR |
| `LOG_FILE` | Path | _(none)_ | Rotating file log path (optional) |
| `STRUCTURED_LOGGING` | bool | `false` | Emit JSON-structured logs to log file |
| `OCR_ENABLED` | bool | `true` | Allow OCR to run (disable to force Docling-only) |
| `OCR_LANG` | str | `en` | PaddleOCR language code |
| `OCR_USE_GPU` | bool | `false` | Use GPU for PaddleOCR |
| `OCR_RENDER_SCALE` | float | `2.0` | PDF→image render zoom (0.5–8.0; higher = better OCR, slower) |
| `DOCLING_ENABLE_TABLES` | bool | `true` | Enable Docling table structure extraction |
| `MAX_PDF_SIZE_MB` | int | `100` | Reject PDFs larger than this |
| `ENABLE_TABLE_FALLBACK` | bool | `true` | Run PyMuPDF geometric table detection alongside Docling |
| `ENABLE_IMAGE_EXTRACTION` | bool | `true` | Extract embedded image metadata |

---

## Programmatic override

```python
from ingestion.config.settings import IngestionSettings
from ingestion.pipelines.ingestion_pipeline import IngestionPipeline

cfg = IngestionSettings(ocr_enabled=False, log_level="DEBUG")
pipeline = IngestionPipeline(config=cfg)
```

---

## Clearing the settings cache

```python
from ingestion.config.settings import get_settings
get_settings.cache_clear()
```
