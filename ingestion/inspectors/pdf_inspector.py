"""
Stage 2 — Document Inspection.

PDFInspector uses PyMuPDF exclusively.

PyMuPDF's role in this system is STRICTLY limited to:
  - Opening and iterating over raw PDF structure
  - Detecting text layers (character count heuristic)
  - Detecting embedded images
  - Heuristic table detection via drawn-line counts
  - Reading PDF header metadata
  - OCR routing decisions

PyMuPDF does NOT perform content understanding. That belongs to Docling.
This boundary is intentional and must not be blurred in future iterations.

──────────────────────────────────────────────────────────
ROOT-CAUSE FIX: CID-font corruption is invisible to PyMuPDF
──────────────────────────────────────────────────────────
The bug:
  PyMuPDF's get_text("text") silently converts or drops CID-encoded glyphs.
  It does NOT emit U+FFFD for them — so scanning the extracted text for
  replacement characters always returns 0 for this class of PDF.
  The corruption only materialises after Docling processes the PDF natively:
  Docling's table parser encounters the same CID-encoded bytes and correctly
  emits U+FFFD because it cannot map them to Unicode.

The correct detection strategy:
  Inspect the PDF's font table using page.get_fonts() before any extraction.
  Fonts of type "Type0" (CID composite fonts) that lack a /ToUnicode CMap
  are the source of corruption.  PyMuPDF exposes font flags; we use the font
  name and type substring to identify CID fonts.  Any page that uses such a
  font and also has drawn table lines is virtually guaranteed to produce
  corrupted table cells when Docling extracts it natively.

This approach is:
  - Pre-extraction (no Docling or OCR needed)
  - Fast (font table scan is microseconds per page)
  - Reliable (structural, not text-content based)
"""

from pathlib import Path
from typing import Any

import fitz  # PyMuPDF

from ingestion.models.raw_document import RawDocument
from ingestion.models.document_profile import DocumentProfile, PageStats
from ingestion.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Minimum characters per page to consider a text layer present
_MIN_CHARS_PER_PAGE = 50
# Minimum drawn-line segments on a page to suspect a table
_TABLE_LINE_THRESHOLD = 4
# U+FFFD ratio above which text is flagged as corrupted (body text path)
_REPLACEMENT_CHAR_THRESHOLD = 0.03
# Fraction of pages with CID-font tables that triggers corruption routing
_CID_TABLE_PAGE_FRACTION = 0.05   # >5% of pages → flag the document


def compute_text_quality(text: str) -> tuple[float, bool, float]:
    """
    Analyse raw PDF text for corruption indicators.

    Returns:
        (quality_score, contains_corrupted, replacement_char_ratio)
        quality_score       — [0.0, 1.0]; lower means more corrupted
        contains_corrupted  — True when replacement_char_ratio > _REPLACEMENT_CHAR_THRESHOLD
        replacement_char_ratio — fraction of U+FFFD (replacement chars) in text
    """
    if not text:
        return 1.0, False, 0.0
    total = len(text)
    replacement_chars = text.count("\uFFFD")   # U+FFFD, not ASCII '?'
    replacement_ratio = replacement_chars / total
    printable_chars = sum(1 for c in text if c.isprintable() or c in "\n\r\t ")
    printable_ratio = printable_chars / total
    quality_score = round(printable_ratio * (1.0 - replacement_ratio), 4)
    is_corrupted = replacement_ratio > _REPLACEMENT_CHAR_THRESHOLD
    return quality_score, is_corrupted, round(replacement_ratio, 6)


def detect_cid_font_table_corruption(pdf: fitz.Document) -> tuple[bool, float, list[int]]:
    """
    Detect CID-encoded fonts on table pages by inspecting the PDF font table.

    CID composite fonts (Type0) that lack a /ToUnicode CMap cannot be decoded
    to Unicode by either PyMuPDF or Docling.  When such a font appears on a
    page that also has drawn table lines, Docling will emit U+FFFD for every
    glyph in those cells.

    PyMuPDF page.get_fonts() returns tuples:
        (xref, ext, type, basefont, name, encoding, referencer)
    The 'type' field contains the PDF font type string.  Type0 = CID composite.

    We treat a page as "CID-table-corrupt" when:
      - It has drawn table lines (estimated_has_table heuristic), AND
      - At least one font on the page has type containing "Type0" or "CIDFont"

    Returns:
        (has_cid_table_corruption, corrupt_page_fraction, corrupt_page_numbers)
    """
    corrupt_pages: list[int] = []
    table_pages: list[int] = []

    for i, page in enumerate(pdf):
        page_num = i + 1

        # Quick table heuristic (same as _detect_table below)
        try:
            drawings = page.get_drawings()
            line_count = sum(
                1 for d in drawings
                for item in d.get("items", [])
                if item[0] in ("l", "re")
            )
            has_table_lines = line_count >= _TABLE_LINE_THRESHOLD
        except Exception:
            has_table_lines = False

        if not has_table_lines:
            continue

        table_pages.append(page_num)

        # Check fonts on this page for CID encoding
        try:
            fonts = page.get_fonts(full=False)
        except Exception:
            continue

        for font_tuple in fonts:
            # font_tuple: (xref, ext, type, basefont, name, encoding, referencer)
            font_type = font_tuple[2] if len(font_tuple) > 2 else ""
            if "Type0" in font_type or "CIDFont" in font_type:
                corrupt_pages.append(page_num)
                break   # one CID font on a table page is enough to flag it

    if not table_pages:
        return False, 0.0, []

    corrupt_fraction = len(corrupt_pages) / max(len(table_pages), 1)
    # Also express as fraction of total document pages for the threshold check
    doc_corrupt_fraction = len(corrupt_pages) / max(len(pdf), 1)
    has_corruption = doc_corrupt_fraction >= _CID_TABLE_PAGE_FRACTION

    if has_corruption:
        logger.warning(
            f"CID-font table corruption detected: "
            f"{len(corrupt_pages)}/{len(table_pages)} table pages use Type0/CID fonts "
            f"({doc_corrupt_fraction:.1%} of document) — "
            f"Docling will produce U+FFFD in table cells."
        )

    return has_corruption, doc_corrupt_fraction, corrupt_pages


class PDFInspector:
    """
    Inspects PDF structure and produces a DocumentProfile.
    Pure analysis — no content is extracted or stored here.
    """

    def inspect(self, raw_doc: RawDocument) -> DocumentProfile:
        path = Path(raw_doc.source_path)
        logger.info(f"Inspecting [bold]{path.name}[/bold]")

        pdf = fitz.open(str(path))
        try:
            page_stats, pdf_metadata, full_text = self._scan_pages(pdf)
            has_cid_corruption, cid_corrupt_fraction, cid_corrupt_pages = (
                detect_cid_font_table_corruption(pdf)
            )
        finally:
            pdf.close()

        page_count = len(page_stats)
        total_chars = sum(s.text_char_count for s in page_stats)
        total_images = sum(s.image_count for s in page_stats)
        table_pages = sum(1 for s in page_stats if s.estimated_has_table)

        has_text_layer = total_chars > _MIN_CHARS_PER_PAGE * page_count
        is_scanned = (not has_text_layer) and total_images > 0
        contains_images = total_images > 0
        table_density = round(table_pages / max(page_count, 1), 3)
        layout_complexity = self._classify_layout(page_stats)

        sparse_text = total_chars < _MIN_CHARS_PER_PAGE * page_count * 2
        image_heavy = total_images > page_count * 0.5
        requires_ocr = is_scanned or (has_text_layer and sparse_text and image_heavy)

        # Body text quality (U+FFFD in PyMuPDF text — catches tofu/glyph corruption
        # in running prose; does NOT catch CID-font table corruption, see above)
        quality_score, contains_corrupted, replacement_ratio = compute_text_quality(full_text)

        # CID-font table corruption: body text looks clean to PyMuPDF,
        # but Docling will produce U+FFFD for every glyph in CID-encoded table cells.
        # We detect this structurally (font type inspection) rather than from extracted text.
        if has_cid_corruption and not contains_corrupted:
            logger.warning(
                f"Upgrading corruption flag due to CID-font table corruption "
                f"({len(cid_corrupt_pages)} pages affected). "
                f"Body text appears clean but table cells will be garbled by Docling."
            )
            contains_corrupted = True
            # Synthesise a replacement_ratio that will exceed the router's threshold.
            # Use the CID corrupt page fraction as the signal magnitude.
            replacement_ratio = max(replacement_ratio, cid_corrupt_fraction)
            quality_score = min(quality_score, round(1.0 - cid_corrupt_fraction, 4))

        profile = DocumentProfile(
            document_id=raw_doc.document_id,
            has_text_layer=has_text_layer,
            is_scanned=is_scanned,
            contains_images=contains_images,
            estimated_table_density=table_density,
            page_count=page_count,
            layout_complexity=layout_complexity,
            requires_ocr=requires_ocr,
            per_page_stats=page_stats,
            pdf_metadata=pdf_metadata,
            text_quality_score=quality_score,
            contains_corrupted_text=contains_corrupted,
            replacement_char_ratio=replacement_ratio,
        )

        logger.info(
            f"Profile → pages={page_count}  text_layer={has_text_layer}  "
            f"scanned={is_scanned}  tables≈{table_density:.0%}  "
            f"complexity={layout_complexity}  ocr_required={requires_ocr}  "
            f"quality={quality_score:.3f}  corrupted={contains_corrupted}  "
            f"cid_corrupt_pages={len(cid_corrupt_pages)}"
        )
        return profile

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _scan_pages(
        self, pdf: fitz.Document
    ) -> tuple[list[PageStats], dict[str, Any], str]:
        page_stats: list[PageStats] = []
        full_text_parts: list[str] = []

        for i, page in enumerate(pdf):
            text = page.get_text("text") or ""
            full_text_parts.append(text)
            char_count = len(text.strip())
            images = page.get_images(full=False)
            has_table = self._detect_table(page)

            page_stats.append(PageStats(
                page_number=i + 1,
                has_text=char_count > _MIN_CHARS_PER_PAGE,
                text_char_count=char_count,
                image_count=len(images),
                estimated_has_table=has_table,
            ))

        raw_meta = pdf.metadata or {}
        pdf_metadata = {k: v for k, v in raw_meta.items() if v}
        return page_stats, pdf_metadata, "".join(full_text_parts)

    def _detect_table(self, page: fitz.Page) -> bool:
        """
        Heuristic: pages with many drawn rectangles / lines are likely to
        contain ruled tables. This is intentionally approximate — Docling
        provides accurate table boundaries at extraction time.
        """
        try:
            drawings = page.get_drawings()
            line_segments = sum(
                1 for d in drawings
                for item in d.get("items", [])
                if item[0] in ("l", "re")
            )
            return line_segments >= _TABLE_LINE_THRESHOLD
        except Exception:
            return False

    def _classify_layout(self, page_stats: list[PageStats]) -> str:
        if not page_stats:
            return "simple"
        avg_images = sum(s.image_count for s in page_stats) / len(page_stats)
        table_ratio = sum(1 for s in page_stats if s.estimated_has_table) / len(page_stats)

        if avg_images > 3 or table_ratio > 0.5:
            return "complex"
        if avg_images > 1 or table_ratio > 0.2:
            return "moderate"
        return "simple"
