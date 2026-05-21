"""
Runtime configuration for the ingestion pipeline.

Priority order (highest wins):
  1. Environment variables  (e.g. OUTPUT_DIR=/data/out)
  2. .env file              (project root or CWD)
  3. Compile-time defaults  (ingestion/config/defaults.py)

Usage:
    from ingestion.config import get_settings
    cfg = get_settings()
    print(cfg.ocr_render_scale)

Re-loading (e.g. in tests):
    get_settings.cache_clear()
    cfg = get_settings()
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ingestion.config import defaults as D


class IngestionSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------ output
    output_dir: Path = Field(default=D.OUTPUT_DIR, alias="OUTPUT_DIR")
    save_json: bool = Field(default=D.SAVE_JSON, alias="SAVE_JSON")
    save_markdown: bool = Field(default=D.SAVE_MARKDOWN, alias="SAVE_MARKDOWN")

    # ------------------------------------------------------------------ logging
    log_level: str = Field(default=D.LOG_LEVEL, alias="LOG_LEVEL")
    log_file: Optional[Path] = Field(default=D.LOG_FILE, alias="LOG_FILE")
    structured_logging: bool = Field(default=D.STRUCTURED_LOGGING, alias="STRUCTURED_LOGGING")

    # ------------------------------------------------------------------ OCR
    ocr_enabled: bool = Field(default=D.OCR_ENABLED, alias="OCR_ENABLED")
    ocr_lang: str = Field(default=D.OCR_LANG, alias="OCR_LANG")
    ocr_use_gpu: bool = Field(default=D.OCR_USE_GPU, alias="OCR_USE_GPU")
    ocr_render_scale: float = Field(default=D.OCR_RENDER_SCALE, alias="OCR_RENDER_SCALE")

    # ------------------------------------------------------------------ docling
    docling_enable_tables: bool = Field(
        default=D.DOCLING_ENABLE_TABLES, alias="DOCLING_ENABLE_TABLES"
    )
    docling_layout_batch_size: int = Field(
        default=D.DOCLING_LAYOUT_BATCH_SIZE, alias="DOCLING_LAYOUT_BATCH_SIZE"
    )
    docling_table_batch_size: int = Field(
        default=D.DOCLING_TABLE_BATCH_SIZE, alias="DOCLING_TABLE_BATCH_SIZE"
    )
    docling_queue_max_size: int = Field(
        default=D.DOCLING_QUEUE_MAX_SIZE, alias="DOCLING_QUEUE_MAX_SIZE"
    )
    docling_page_chunk_size: int = Field(
        default=D.DOCLING_PAGE_CHUNK_SIZE, alias="DOCLING_PAGE_CHUNK_SIZE"
    )
    docling_force_backend_text: bool = Field(
        default=D.DOCLING_FORCE_BACKEND_TEXT, alias="DOCLING_FORCE_BACKEND_TEXT"
    )

    # ------------------------------------------------------------------ pipeline
    max_pdf_size_mb: int = Field(default=D.MAX_PDF_SIZE_MB, alias="MAX_PDF_SIZE_MB")
    enable_table_fallback: bool = Field(
        default=D.ENABLE_TABLE_FALLBACK, alias="ENABLE_TABLE_FALLBACK"
    )
    enable_image_extraction: bool = Field(
        default=D.ENABLE_IMAGE_EXTRACTION, alias="ENABLE_IMAGE_EXTRACTION"
    )

    # ------------------------------------------------------------------ mistral
    mistral_enabled: bool = Field(default=D.MISTRAL_ENABLED, alias="MISTRAL_ENABLED")
    mistral_api_key: Optional[str] = Field(default=D.MISTRAL_API_KEY, alias="MISTRAL_API_KEY")
    mistral_model: str = Field(default=D.MISTRAL_MODEL, alias="MISTRAL_MODEL")

    # ------------------------------------------------------------------ text quality thresholds
    text_quality_threshold: float = Field(
        default=D.TEXT_QUALITY_THRESHOLD, alias="TEXT_QUALITY_THRESHOLD"
    )
    replacement_char_threshold: float = Field(
        default=D.REPLACEMENT_CHAR_THRESHOLD, alias="REPLACEMENT_CHAR_THRESHOLD"
    )

    # ------------------------------------------------------------------ validators
    @field_validator("log_level")
    @classmethod
    def _validate_log_level(cls, v: str) -> str:
        valid = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = v.upper()
        if upper not in valid:
            raise ValueError(f"log_level must be one of {valid}, got: {v!r}")
        return upper

    @field_validator("ocr_render_scale")
    @classmethod
    def _validate_render_scale(cls, v: float) -> float:
        if not (0.5 <= v <= 8.0):
            raise ValueError(f"ocr_render_scale must be between 0.5 and 8.0, got: {v}")
        return v

    @field_validator("max_pdf_size_mb")
    @classmethod
    def _validate_max_size(cls, v: int) -> int:
        if v < 1:
            raise ValueError("max_pdf_size_mb must be >= 1")
        return v


@functools.lru_cache(maxsize=1)
def get_settings() -> IngestionSettings:
    """Return the singleton settings instance (cached after first call)."""
    return IngestionSettings()
