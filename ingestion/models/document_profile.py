"""
Stage 2 output — produced by PDFInspector.
Describes the structural characteristics of the PDF, not its content.
Used exclusively for routing decisions in Stage 3.
"""

from typing import Any
from pydantic import BaseModel


class PageStats(BaseModel):
    page_number: int
    has_text: bool
    text_char_count: int
    image_count: int
    estimated_has_table: bool  # heuristic via drawn-line count


class DocumentProfile(BaseModel):
    document_id: str
    has_text_layer: bool
    is_scanned: bool               # True when no text layer + images present
    contains_images: bool
    estimated_table_density: float  # fraction of pages with detected tables [0, 1]
    page_count: int
    layout_complexity: str          # "simple" | "moderate" | "complex"
    requires_ocr: bool
    per_page_stats: list[PageStats]
    pdf_metadata: dict[str, Any]    # raw metadata from the PDF header
    # Text quality analysis (set by PDFInspector; used for Mistral routing)
    text_quality_score: float = 1.0          # [0, 1] — lower = more corrupted
    contains_corrupted_text: bool = False    # True when replacement_char_ratio exceeds threshold
    replacement_char_ratio: float = 0.0      # fraction of U+FFFD replacement chars in full text
