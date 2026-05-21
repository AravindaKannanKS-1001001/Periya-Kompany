"""
Stage 3 output — produced by ExtractionRouter.
Specifies which extraction strategy applies to this document and which
pages (if any) require OCR. Downstream extractors read this plan;
they never re-inspect the PDF themselves.
"""

from enum import Enum
from pydantic import BaseModel, Field


class ExtractionStrategy(str, Enum):
    DOCLING = "docling"                  # native text PDF — full Docling pipeline
    OCR = "ocr"                          # fully scanned — PaddleOCR pipeline
    HYBRID = "hybrid"                    # mixed — Docling for text pages, OCR for image pages
    MISTRAL = "mistral"                  # corrupted native text — Mistral OCR API
    HYBRID_MISTRAL = "hybrid_mistral"    # mixed doc with corrupted text — Mistral + OCR


class ExtractionPlan(BaseModel):
    document_id: str
    strategy: ExtractionStrategy
    use_docling: bool
    use_ocr: bool
    use_mistral: bool = False
    ocr_pages: list[int] = Field(default_factory=list)      # 1-based page numbers routed to OCR
    mistral_pages: list[int] = Field(default_factory=list)  # 1-based page numbers routed to Mistral
    notes: list[str] = Field(default_factory=list)          # human-readable routing rationale
