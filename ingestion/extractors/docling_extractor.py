"""
Stage 4 (primary path) — Semantic Extraction via Docling.
Config-aware: respects DOCLING_* settings from IngestionSettings.

Docling's role in this system:
  - Layout-aware parsing of native-text PDFs
  - Semantic block classification (headings, paragraphs, lists, captions)
  - Table structure extraction with row/column boundaries
  - Document hierarchy reconstruction

This extractor does NOT interpret engineering content.
It produces a universal ExtractedContent object that is content-agnostic.

Memory management:
  - layout_batch_size=1 / table_batch_size=1 eliminates the 4× per-batch
    image-cache spike that causes std::bad_alloc on image-heavy pages.
  - queue_max_size=4 caps the number of rasterised pages buffered across
    inter-stage queues (default was 100).
  - DOCLING_PAGE_CHUNK_SIZE > 0 enables chunked page_range extraction so
    each chunk's ConversionResult is dereferenced and GC'd before the next.

Docling API target: docling >= 2.0 (docling-core backed)
"""

from __future__ import annotations

import gc
import uuid
from pathlib import Path

from ingestion.models.raw_document import RawDocument
from ingestion.models.extracted_content import (
    BoundingBox,
    ExtractedContent,
    ImageData,
    TableData,
    TextBlock,
)
from ingestion.utils.logging_utils import get_logger
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ingestion.config.settings import IngestionSettings

logger = get_logger(__name__)


def _make_bbox(prov_item) -> BoundingBox | None:
    """Convert a Docling ProvenanceItem bbox to our BoundingBox model."""
    try:
        b = prov_item.bbox
        return BoundingBox(x0=b.l, y0=b.t, x1=b.r, y1=b.b)
    except Exception:
        return None


def _get_page_number(element) -> int:
    try:
        if element.prov:
            return element.prov[0].page_no
    except Exception:
        pass
    return 1


def _get_bbox(element) -> BoundingBox | None:
    try:
        if element.prov:
            return _make_bbox(element.prov[0])
    except Exception:
        pass
    return None


class DoclingExtractor:
    """
    Wraps the Docling DocumentConverter.
    Initialised once and reused across documents (converter is stateless).
    """

    def __init__(self, config: IngestionSettings | None = None) -> None:
        if config is None:
            from ingestion.config.settings import get_settings
            config = get_settings()
        self._config = config
        self._converter = self._build_converter()

    def _build_converter(self):
        try:
            from docling.document_converter import DocumentConverter, PdfFormatOption
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions

            # Attempt to pass memory-optimisation kwargs (docling >= 2.x threaded pipeline).
            # Fall back to minimal options if the installed version rejects them.
            try:
                pipeline_options = PdfPipelineOptions(
                    do_ocr=False,
                    do_table_structure=getattr(self._config, "docling_enable_tables", True),
                    layout_batch_size=getattr(self._config, "docling_layout_batch_size", 1),
                    table_batch_size=getattr(self._config, "docling_table_batch_size", 1),
                    queue_max_size=getattr(self._config, "docling_queue_max_size", 4),
                    force_backend_text=getattr(self._config, "docling_force_backend_text", False),
                )
            except TypeError:
                pipeline_options = PdfPipelineOptions(
                    do_ocr=False,
                    do_table_structure=getattr(self._config, "docling_enable_tables", True),
                )

            return DocumentConverter(
                format_options={
                    InputFormat.PDF: PdfFormatOption(
                        pipeline_options=pipeline_options
                    )
                }
            )
        except (ImportError, TypeError):
            # Older Docling versions where PdfFormatOption doesn't exist
            from docling.document_converter import DocumentConverter
            return DocumentConverter()

    # ------------------------------------------------------------------
    # Public extraction entry point
    # ------------------------------------------------------------------

    def extract(self, raw_doc: RawDocument) -> ExtractedContent:
        path = Path(raw_doc.source_path)
        chunk_size = getattr(self._config, "docling_page_chunk_size", 0)

        if chunk_size > 0:
            return self._extract_chunked(raw_doc, path, chunk_size)
        return self._extract_full(raw_doc, path)

    # ------------------------------------------------------------------
    # Full-document extraction (chunk_size == 0)
    # ------------------------------------------------------------------

    def _extract_full(self, raw_doc: RawDocument, path: Path) -> ExtractedContent:
        logger.info(f"Docling extracting [bold]{path.name}[/bold]")

        result = self._converter.convert(str(path))
        doc = result.document

        text_blocks = self._extract_text_blocks(doc)
        tables = self._extract_tables(doc)
        raw_text = self._safe_export_text(doc)

        logger.info(
            f"Docling → {len(text_blocks)} blocks  "
            f"{len(tables)} tables  {len(raw_text):,} chars"
        )

        return ExtractedContent(
            document_id=raw_doc.document_id,
            text_blocks=text_blocks,
            tables=tables,
            images=[],          # image metadata injected later by ImageExtractor
            raw_text=raw_text,
            extraction_source="docling",
        )

    # ------------------------------------------------------------------
    # Chunked extraction (chunk_size > 0)
    # ------------------------------------------------------------------

    def _extract_chunked(
        self, raw_doc: RawDocument, path: Path, chunk_size: int
    ) -> ExtractedContent:
        page_count = self._get_page_count(path)
        logger.info(
            f"Docling chunked extracting [bold]{path.name}[/bold] "
            f"— {page_count} pages, chunk_size={chunk_size}"
        )

        all_text_blocks: list[TextBlock] = []
        all_tables: list[TableData] = []
        raw_text_parts: list[str] = []
        warnings: list[str] = []
        chunk_num = 0

        for start in range(1, page_count + 1, chunk_size):
            end = min(start + chunk_size - 1, page_count)
            chunk_num += 1
            result = None
            try:
                logger.info(f"Docling chunk {chunk_num}: pages {start}–{end}")
                result = self._converter.convert(str(path), page_range=(start, end))
                doc = result.document

                chunk_blocks = self._extract_text_blocks(doc)
                chunk_tables = self._extract_tables(doc)
                chunk_text = self._safe_export_text(doc)

                all_text_blocks.extend(chunk_blocks)
                all_tables.extend(chunk_tables)
                if chunk_text.strip():
                    raw_text_parts.append(chunk_text)

                logger.info(
                    f"Chunk {start}–{end} → {len(chunk_blocks)} blocks  "
                    f"{len(chunk_tables)} tables"
                )

            except Exception as exc:
                msg = (
                    f"Chunk pages {start}–{end} failed with "
                    f"{type(exc).__name__}: {str(exc)[:200]} — continuing extraction."
                )
                logger.warning(msg)
                warnings.append(msg)
            finally:
                result = None   # dereference ConversionResult (holds page bitmaps + tensors)
                gc.collect()

        raw_text = "\n\n".join(raw_text_parts)
        logger.info(
            f"Docling chunked → {len(all_text_blocks)} blocks  "
            f"{len(all_tables)} tables  {len(raw_text):,} chars"
        )

        return ExtractedContent(
            document_id=raw_doc.document_id,
            text_blocks=all_text_blocks,
            tables=all_tables,
            images=[],
            raw_text=raw_text,
            extraction_source="docling",
            warnings=warnings,
        )

    def _get_page_count(self, path: Path) -> int:
        """Return PDF page count using PyMuPDF (inspection-only; never content extraction)."""
        try:
            import fitz
            pdf = fitz.open(str(path))
            count = len(pdf)
            pdf.close()
            return count
        except Exception:
            return 9999  # fitz is always present in this project; unreachable in practice

    # ------------------------------------------------------------------
    # Text block extraction
    # ------------------------------------------------------------------

    def _extract_text_blocks(self, doc) -> list[TextBlock]:
        blocks: list[TextBlock] = []

        for element, _depth in doc.iterate_items():
            cls_name = element.__class__.__name__

            if cls_name == "TableItem":
                continue  # processed separately

            text = self._get_text(element)
            if not text.strip():
                continue

            block_type, level = self._classify_element(cls_name, element)
            page_num = _get_page_number(element)
            bbox = _get_bbox(element)

            blocks.append(TextBlock(
                block_id=str(uuid.uuid4()),
                page_number=page_num,
                block_type=block_type,
                text=text,
                bbox=bbox,
                level=level,
            ))

        return blocks

    def _get_text(self, element) -> str:
        for attr in ("text", "orig"):
            val = getattr(element, attr, None)
            if isinstance(val, str):
                return val
        try:
            return element.export_to_text()
        except Exception:
            return ""

    def _classify_element(self, cls_name: str, element) -> tuple[str, int | None]:
        if cls_name == "SectionHeaderItem":
            level = getattr(element, "level", None)
            if isinstance(level, int):
                return "heading", level
            return "heading", None
        if cls_name == "ListItem":
            return "list_item", None
        if cls_name in ("TextItem", "DocItem"):
            return "paragraph", None
        if "caption" in cls_name.lower():
            return "caption", None
        if "footer" in cls_name.lower():
            return "footer", None
        return "unknown", None

    # ------------------------------------------------------------------
    # Table extraction
    # ------------------------------------------------------------------

    def _extract_tables(self, doc) -> list[TableData]:
        tables: list[TableData] = []

        for element, _depth in doc.iterate_items():
            if element.__class__.__name__ != "TableItem":
                continue

            try:
                rows, headers = self._parse_table_data(element)
                if not rows:
                    continue

                page_num = _get_page_number(element)
                bbox = _get_bbox(element)

                tables.append(TableData(
                    table_id=str(uuid.uuid4()),
                    page_number=page_num,
                    rows=rows,
                    headers=headers if headers else None,
                    bbox=bbox,
                    row_count=len(rows),
                    col_count=len(rows[0]) if rows else 0,
                ))

            except Exception as exc:
                logger.warning(f"Skipping malformed table: {exc}")
                continue

        return tables

    def _parse_table_data(self, element) -> tuple[list[list[str]], list[str]]:
        """Try multiple Docling table export APIs for version compatibility."""

        # Preferred: structured grid access (docling >= 2.x)
        try:
            grid = element.data.grid
            rows: list[list[str]] = []
            header_row: list[str] = []
            has_headers = False

            for row_cells in grid:
                row_texts = [cell.text or "" for cell in row_cells]
                if any(getattr(c, "column_header", False) for c in row_cells):
                    header_row = row_texts
                    has_headers = True
                else:
                    rows.append(row_texts)

            return rows, header_row if has_headers else []
        except Exception:
            pass

        # Fallback: DataFrame export
        try:
            import pandas as pd
            df: pd.DataFrame = element.export_to_dataframe()
            rows = [[str(c) if c is not None else "" for c in row] for row in df.values.tolist()]
            headers = [str(h) for h in df.columns.tolist()]
            return rows, headers
        except Exception:
            pass

        return [], []

    def _safe_export_text(self, doc) -> str:
        for method in ("export_to_text", "export_to_markdown"):
            try:
                return getattr(doc, method)()
            except Exception:
                continue
        return ""
