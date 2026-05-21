"""
Stage 4 (Mistral path) — OCR via Mistral OCR API.

Used when: native text layer exists but is corrupted (garbled characters,
high U+FFFD ratio). Mistral's OCR produces clean markdown from the rendered
page images, bypassing the corrupt text layer entirely.

This extractor does NOT interpret engineering content.
It produces a universal ExtractedContent object that is content-agnostic.

Requirements:
  pip install mistralai>=1.0.0
  MISTRAL_API_KEY=<your-key>
  MISTRAL_ENABLED=true
"""

from __future__ import annotations

import uuid
from pathlib import Path

from ingestion.models.raw_document import RawDocument
from ingestion.models.extracted_content import ExtractedContent, TextBlock
from ingestion.utils.logging_utils import get_logger
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ingestion.config.settings import IngestionSettings

logger = get_logger(__name__)


class MistralExtractor:
    """
    Wraps the Mistral OCR API.
    Uploads the PDF, requests OCR, parses markdown response into TextBlocks.
    """

    def __init__(self, config: IngestionSettings | None = None) -> None:
        if config is None:
            from ingestion.config.settings import get_settings
            config = get_settings()
        self._config = config
        self._api_key = config.mistral_api_key
        self._model = config.mistral_model

    def extract(self, raw_doc: RawDocument) -> ExtractedContent:
        path = Path(raw_doc.source_path)
        logger.info(f"Mistral OCR extracting [bold]{path.name}[/bold]")

        if not self._api_key:
            logger.warning("MISTRAL_API_KEY is not set — returning empty content.")
            return ExtractedContent(
                document_id=raw_doc.document_id,
                extraction_source="mistral_skipped",
                warnings=["MISTRAL_API_KEY not configured."],
            )

        try:
            from mistralai import Mistral
        except ImportError:
            logger.warning("mistralai package not installed — returning empty content.")
            return ExtractedContent(
                document_id=raw_doc.document_id,
                extraction_source="mistral_skipped",
                warnings=["mistralai package not installed. Run: pip install mistralai>=1.0.0"],
            )

        client = Mistral(api_key=self._api_key)
        file_id: str | None = None

        try:
            # Upload the PDF
            with open(str(path), "rb") as f:
                upload_response = client.files.upload(
                    file={"file_name": path.name, "content": f},
                    purpose="ocr",
                )
            file_id = upload_response.id
            logger.info(f"Mistral: uploaded {path.name} → file_id={file_id}")

            # Get signed URL for the uploaded file
            signed_url = client.files.get_signed_url(file_id=file_id)

            # Run OCR
            ocr_response = client.ocr.process(
                model=self._model,
                document={
                    "type": "document_url",
                    "document_url": signed_url.url,
                },
            )

        finally:
            # Always clean up the uploaded file
            if file_id:
                try:
                    client.files.delete(file_id=file_id)
                    logger.info(f"Mistral: deleted uploaded file {file_id}")
                except Exception as cleanup_exc:
                    logger.warning(f"Mistral: failed to delete file {file_id}: {cleanup_exc}")

        text_blocks = self._parse_pages(ocr_response)
        raw_text = "\n\n".join(b.text for b in text_blocks if b.text.strip())

        logger.info(
            f"Mistral → {len(text_blocks)} blocks  {len(raw_text):,} chars"
        )

        return ExtractedContent(
            document_id=raw_doc.document_id,
            text_blocks=text_blocks,
            tables=[],
            images=[],
            raw_text=raw_text,
            extraction_source=f"mistral:{self._model}",
        )

    def _parse_pages(self, ocr_response) -> list[TextBlock]:
        """Convert Mistral OCR page responses into TextBlocks."""
        blocks: list[TextBlock] = []

        try:
            pages = ocr_response.pages or []
        except AttributeError:
            return blocks

        for page in pages:
            try:
                page_num = (getattr(page, "index", 0) or 0) + 1
                markdown = getattr(page, "markdown", "") or ""
                if not markdown.strip():
                    continue

                page_blocks = self._parse_markdown(markdown, page_num)
                blocks.extend(page_blocks)
            except Exception as exc:
                logger.warning(f"Mistral: failed to parse page {getattr(page, 'index', '?')}: {exc}")

        return blocks

    def _parse_markdown(self, markdown: str, page_num: int) -> list[TextBlock]:
        """
        Split page markdown into typed TextBlocks.
        Lines starting with # are headings; everything else is paragraphs.
        Empty lines are skipped.
        """
        blocks: list[TextBlock] = []
        current_para: list[str] = []

        def _flush_para() -> None:
            text = "\n".join(current_para).strip()
            if text:
                blocks.append(TextBlock(
                    block_id=str(uuid.uuid4()),
                    page_number=page_num,
                    block_type="paragraph",
                    text=text,
                ))
            current_para.clear()

        for line in markdown.splitlines():
            if line.startswith("#"):
                _flush_para()
                level = min(len(line) - len(line.lstrip("#")), 6)
                title = line.lstrip("#").strip()
                if title:
                    blocks.append(TextBlock(
                        block_id=str(uuid.uuid4()),
                        page_number=page_num,
                        block_type="heading",
                        text=title,
                        level=level,
                    ))
            elif line.strip() == "":
                _flush_para()
            else:
                current_para.append(line)

        _flush_para()
        return blocks
