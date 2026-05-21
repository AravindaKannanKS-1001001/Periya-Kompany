"""
Stage 5 output — produced by the structure preservation step in the pipeline.
Organises ExtractedContent into a page-ordered, hierarchy-aware document.
Coordinates, section boundaries, and table positions are preserved so that
downstream phases can recover layout context.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field
from ingestion.models.extracted_content import TextBlock, TableData, ImageData


class PageContent(BaseModel):
    page_number: int
    width: Optional[float] = None   # points
    height: Optional[float] = None  # points
    text_blocks: list[TextBlock]
    tables: list[TableData]
    images: list[ImageData]
    raw_text: str                    # ordered concatenation of page text blocks


class SectionNode(BaseModel):
    """Recursive section tree built from heading blocks."""
    level: int
    title: str
    content_block_ids: list[str] = Field(default_factory=list)  # block_ids of non-heading children
    children: list[SectionNode] = Field(default_factory=list)

    model_config = {"arbitrary_types_allowed": True}


SectionNode.model_rebuild()


class StructuredDocument(BaseModel):
    document_id: str
    pages: list[PageContent] = Field(default_factory=list)
    section_hierarchy: list[SectionNode] = Field(default_factory=list)
    full_text: str = ""
    table_count: int = 0
    image_count: int = 0
    block_count: int = 0
