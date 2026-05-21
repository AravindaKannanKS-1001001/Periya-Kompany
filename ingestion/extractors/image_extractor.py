"""
Image metadata extraction using PyMuPDF.

This extractor records ALL embedded images in the PDF: their position,
dimensions, format, and PyMuPDF internal cross-reference number (xref).

It does NOT interpret image content — that belongs to future phases
(e.g., a vision model that reads product photos or spec diagrams).

The xref number is preserved so downstream systems can retrieve the raw
image bytes from the original PDF without re-running this pipeline.
"""

import uuid
from pathlib import Path

import fitz  # PyMuPDF

from ingestion.models.raw_document import RawDocument
from ingestion.models.extracted_content import BoundingBox, ImageData
from ingestion.utils.logging_utils import get_logger

logger = get_logger(__name__)

# Numeric colorspace-code → extension; constants vary by PyMuPDF version
_FORMAT_MAP: dict[int, str] = {}
for _name, _ext in [
    ("IMAGE_FORMAT_PNG", "png"),
    ("IMAGE_FORMAT_JPEG", "jpeg"),
    ("IMAGE_FORMAT_JPX", "jpx"),
    ("IMAGE_FORMAT_JBIG2", "jbig2"),
    ("IMAGE_FORMAT_BMP", "bmp"),
    ("IMAGE_FORMAT_GIF", "gif"),
    ("IMAGE_FORMAT_TIFF", "tiff"),
]:
    _code = getattr(fitz, _name, None)
    if _code is not None:
        _FORMAT_MAP[_code] = _ext


class ImageExtractor:
    """Extracts image metadata from every page in the PDF."""

    def extract(self, raw_doc: RawDocument) -> list[ImageData]:
        path = Path(raw_doc.source_path)
        logger.info(f"ImageExtractor scanning [bold]{path.name}[/bold]")

        pdf = fitz.open(str(path))
        all_images: list[ImageData] = []

        try:
            for page_idx in range(len(pdf)):
                page = pdf[page_idx]
                images = self._extract_page_images(pdf, page, page_idx + 1)
                all_images.extend(images)
        finally:
            pdf.close()

        logger.info(f"ImageExtractor → {len(all_images)} image(s) found")
        return all_images

    def _extract_page_images(
        self, pdf: fitz.Document, page: fitz.Page, page_num: int
    ) -> list[ImageData]:
        images: list[ImageData] = []
        seen_xrefs: set[int] = set()

        for img_info in page.get_images(full=True):
            xref = img_info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)

            try:
                image_data = self._build_image_data(pdf, page, xref, page_num)
                if image_data:
                    images.append(image_data)
            except Exception as exc:
                logger.warning(f"Page {page_num}: image xref={xref} skipped — {exc}")

        return images

    def _build_image_data(
        self,
        pdf: fitz.Document,
        page: fitz.Page,
        xref: int,
        page_num: int,
    ) -> ImageData | None:
        base_image = pdf.extract_image(xref)
        if not base_image:
            return None

        width = base_image.get("width", 0)
        height = base_image.get("height", 0)
        fmt_code = base_image.get("colorspace", 0)
        ext = base_image.get("ext", "unknown")

        # Prefer extension string; fall back to format-code map
        fmt = ext if ext and ext != "unknown" else _FORMAT_MAP.get(fmt_code, "unknown")

        # Find the image's bounding box on the page
        bbox = self._find_image_bbox(page, xref)

        return ImageData(
            image_id=str(uuid.uuid4()),
            page_number=page_num,
            bbox=bbox,
            width=width,
            height=height,
            format=fmt,
            xref=xref,
        )

    def _find_image_bbox(self, page: fitz.Page, xref: int) -> BoundingBox | None:
        """Locate the bounding box of an image on the page via its xref."""
        try:
            for block in page.get_text("rawdict", flags=0)["blocks"]:
                if block.get("type") == 1:  # type 1 = image block
                    if block.get("xref") == xref:
                        r = block["bbox"]
                        return BoundingBox(x0=r[0], y0=r[1], x1=r[2], y1=r[3])
        except Exception:
            pass
        return None
