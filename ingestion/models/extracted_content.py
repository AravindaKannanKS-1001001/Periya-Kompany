"""
Stage 4 output — produced by extractors (Docling / OCR / hybrid).
Universal content representation. No engineering fields here — just
structural content objects that future phases will interpret.
"""

import uuid
from typing import Optional
from pydantic import BaseModel, Field


class BoundingBox(BaseModel):
    x0: float
    y0: float
    x1: float
    y1: float


class TextBlock(BaseModel):
    block_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    page_number: int
    # heading | paragraph | list_item | caption | footer | table_caption | unknown
    block_type: str
    text: str
    bbox: Optional[BoundingBox] = None
    confidence: Optional[float] = None  # OCR confidence or Docling score
    level: Optional[int] = None         # heading depth (1 = H1, 2 = H2 …)

    model_config = {"frozen": False}


class TableData(BaseModel):
    table_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    page_number: int
    rows: list[list[Optional[str]]] = Field(default_factory=list)  # None = sanitized corrupted cell
    headers: Optional[list[Optional[str]]] = None
    bbox: Optional[BoundingBox] = None
    row_count: int
    col_count: int


class ImageData(BaseModel):
    image_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    page_number: int
    bbox: Optional[BoundingBox] = None
    width: int
    height: int
    format: str   # "png" | "jpeg" | "unknown"
    xref: Optional[int] = None  # PyMuPDF internal cross-reference number


class ExtractedContent(BaseModel):
    document_id: str
    text_blocks: list[TextBlock] = Field(default_factory=list)
    tables: list[TableData] = Field(default_factory=list)
    images: list[ImageData] = Field(default_factory=list)
    raw_text: str = ""             # full concatenated text, preserving order
    extraction_source: str = "unknown"  # "docling" | "ocr" | "hybrid"
    warnings: list[str] = Field(default_factory=list)
