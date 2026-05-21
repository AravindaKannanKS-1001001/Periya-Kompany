"""
Table extraction using PyMuPDF's native table finder (>= 1.23.0).

This module is a COMPLEMENT to DoclingExtractor's table extraction.
It uses PyMuPDF's geometric line-detection approach, which is reliable
on ruled tables where Docling's ML-based detection may struggle.

Use cases:
  - Standalone table extraction during inspection/debugging
  - Cross-validation against Docling tables
  - Fallback when Docling is unavailable

The extractor is NOT used by default in the main pipeline — it can be
plugged in via configuration or invoked directly in HITL tooling.
"""

import uuid
from pathlib import Path

import fitz  # PyMuPDF

from ingestion.models.raw_document import RawDocument
from ingestion.models.extracted_content import BoundingBox, TableData
from ingestion.utils.logging_utils import get_logger

logger = get_logger(__name__)


class TableExtractor:
    """
    PyMuPDF-based geometric table extractor.
    Works on any page regardless of OCR/text-layer status.
    """

    def extract(self, raw_doc: RawDocument) -> list[TableData]:
        path = Path(raw_doc.source_path)
        logger.info(f"TableExtractor scanning [bold]{path.name}[/bold]")

        pdf = fitz.open(str(path))
        all_tables: list[TableData] = []

        try:
            for page_idx in range(len(pdf)):
                page = pdf[page_idx]
                page_tables = self._extract_page_tables(page, page_idx + 1)
                all_tables.extend(page_tables)
        finally:
            pdf.close()

        logger.info(f"TableExtractor → {len(all_tables)} table(s) found")
        return all_tables

    def _extract_page_tables(
        self, page: fitz.Page, page_num: int
    ) -> list[TableData]:
        tables: list[TableData] = []

        try:
            # find_tables() is available in PyMuPDF >= 1.23.0
            detected = page.find_tables()
        except AttributeError:
            logger.warning(
                "PyMuPDF < 1.23.0 — find_tables() not available. "
                "Upgrade to enable geometric table extraction."
            )
            return []

        for tab in detected.tables:
            try:
                rows = self._extract_rows(tab)
                if not rows:
                    continue

                rect = tab.bbox
                bbox = BoundingBox(x0=rect[0], y0=rect[1], x1=rect[2], y1=rect[3])

                tables.append(TableData(
                    table_id=str(uuid.uuid4()),
                    page_number=page_num,
                    rows=rows,
                    headers=rows[0] if rows else None,
                    bbox=bbox,
                    row_count=len(rows),
                    col_count=len(rows[0]) if rows else 0,
                ))
            except Exception as exc:
                logger.warning(f"Page {page_num}: table parse failed — {exc}")
                continue

        return tables

    def _extract_rows(self, tab) -> list[list[str]]:
        """Convert a PyMuPDF Table object to a list of row lists."""
        rows: list[list[str]] = []
        try:
            # to_pandas() is available when pandas is installed
            df = tab.to_pandas()
            for row in df.values.tolist():
                rows.append([str(c) if c is not None else "" for c in row])
            return rows
        except Exception:
            pass

        # Fallback: extract() returns list of row dicts
        try:
            for row in tab.extract():
                if row is None:
                    continue
                rows.append([str(c) if c is not None else "" for c in row])
            return rows
        except Exception:
            return []
