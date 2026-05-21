"""
Stage 4 (OCR path) — PaddleOCR-based text extraction.

OCR runs ONLY when the ExtractionRouter determines it is required:
  - Fully scanned PDFs (no text layer)
  - Specific pages in a hybrid document that contain no native text

Render scale, language, and GPU usage are all driven by IngestionSettings.
PaddleOCR is imported lazily so the module loads even without it installed.
"""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import TYPE_CHECKING

import fitz  # PyMuPDF — page rendering only
import numpy as np
from PIL import Image

from ingestion.models.raw_document import RawDocument
from ingestion.models.extracted_content import (
    BoundingBox,
    ExtractedContent,
    TextBlock,
)
from ingestion.utils.logging_utils import get_logger

if TYPE_CHECKING:
    from ingestion.config.settings import IngestionSettings

logger = get_logger(__name__)


class OCRExtractor:
    """
    PaddleOCR-backed extractor for scanned or image-dominant pages.
    All runtime behaviour is controlled via IngestionSettings.
    """

    def __init__(self, config: IngestionSettings | None = None) -> None:
        if config is None:
            from ingestion.config.settings import get_settings
            config = get_settings()
        self._config = config
        self._ocr = None  # lazy init — model loads on first use

    @property
    def render_scale(self) -> float:
        return self._config.ocr_render_scale

    def _get_ocr(self):
        if self._ocr is None:
            try:
                from paddleocr import PaddleOCR
                self._ocr = PaddleOCR(
                    use_angle_cls=True,
                    lang=self._config.ocr_lang,
                    use_gpu=self._config.ocr_use_gpu,
                    show_log=False,
                )
                logger.info(
                    f"PaddleOCR initialised  "
                    f"lang={self._config.ocr_lang}  gpu={self._config.ocr_use_gpu}"
                )
            except ImportError as exc:
                raise RuntimeError(
                    "PaddleOCR is not installed. "
                    "Install it with: pip install paddlepaddle paddleocr"
                ) from exc
        return self._ocr

    def extract(self, raw_doc: RawDocument, ocr_pages: list[int]) -> ExtractedContent:
        path = Path(raw_doc.source_path)
        logger.info(
            f"OCR extracting [bold]{path.name}[/bold] "
            f"— {len(ocr_pages)} page(s)  scale={self.render_scale}×"
        )

        pdf = fitz.open(str(path))
        all_blocks: list[TextBlock] = []
        warnings: list[str] = []

        try:
            for page_num in ocr_pages:
                if page_num < 1 or page_num > len(pdf):
                    warnings.append(f"OCR requested for out-of-range page {page_num}")
                    continue
                page = pdf[page_num - 1]
                blocks = self._ocr_page(page, page_num, warnings)
                all_blocks.extend(blocks)
        finally:
            pdf.close()

        raw_text = "\n".join(b.text for b in all_blocks)
        logger.info(f"OCR → {len(all_blocks)} blocks  {len(raw_text):,} chars")

        return ExtractedContent(
            document_id=raw_doc.document_id,
            text_blocks=all_blocks,
            raw_text=raw_text,
            extraction_source="ocr",
            warnings=warnings,
        )

    # ------------------------------------------------------------------

    def _ocr_page(
        self, page: fitz.Page, page_num: int, warnings: list[str]
    ) -> list[TextBlock]:
        try:
            img_array = self._render_page(page)
        except Exception as exc:
            warnings.append(f"Page {page_num}: render failed — {exc}")
            return []

        ocr = self._get_ocr()
        try:
            result = ocr.ocr(img_array, cls=True)
        except Exception as exc:
            warnings.append(f"Page {page_num}: OCR failed — {exc}")
            return []

        blocks: list[TextBlock] = []
        scale = self.render_scale

        if result and result[0]:
            for line in result[0]:
                bbox_points, (text, confidence) = line
                if not text.strip():
                    continue
                xs = [p[0] / scale for p in bbox_points]
                ys = [p[1] / scale for p in bbox_points]
                bbox = BoundingBox(x0=min(xs), y0=min(ys), x1=max(xs), y1=max(ys))
                blocks.append(TextBlock(
                    block_id=str(uuid.uuid4()),
                    page_number=page_num,
                    block_type="paragraph",
                    text=text,
                    bbox=bbox,
                    confidence=float(confidence),
                ))

        return blocks

    def _render_page(self, page: fitz.Page) -> np.ndarray:
        s = self.render_scale
        mat = fitz.Matrix(s, s)
        pix = page.get_pixmap(matrix=mat, colorspace=fitz.csRGB)
        img_bytes = pix.tobytes("png")
        img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
        return np.array(img)
