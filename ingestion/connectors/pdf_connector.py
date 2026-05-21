"""
Stage 1 — Source Acquisition.

PDFConnector is responsible for:
  - Validating the source file exists and is accessible
  - Computing a content-addressable checksum (SHA-256)
  - Capturing file-level metadata
  - Producing a RawDocument that uniquely identifies this ingestion event

It does NOT open or parse the PDF. That is PDFInspector's job.
Future connectors (URL, S3, dealer API) implement the same .acquire() interface.
"""

import mimetypes
import uuid
from datetime import datetime, timezone
from pathlib import Path

from ingestion.models.raw_document import RawDocument
from ingestion.utils.file_utils import compute_sha256
from ingestion.utils.logging_utils import get_logger

logger = get_logger(__name__)


class PDFConnector:
    """Acquires a PDF from the local filesystem and produces a RawDocument."""

    def acquire(self, path: str | Path) -> RawDocument:
        path = Path(path).resolve()

        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {path}")
        if not path.is_file():
            raise ValueError(f"Path is not a file: {path}")

        logger.info(f"Acquiring [bold]{path.name}[/bold] ({path.stat().st_size:,} bytes)")

        checksum = compute_sha256(path)
        file_size = path.stat().st_size
        mime_type = mimetypes.guess_type(str(path))[0] or "application/pdf"
        document_id = str(uuid.uuid4())

        doc = RawDocument(
            document_id=document_id,
            source_path=str(path),
            source_type="pdf",
            checksum=checksum,
            file_size=file_size,
            mime_type=mime_type,
            ingestion_timestamp=datetime.now(timezone.utc),
        )

        logger.info(
            f"RawDocument created  id={doc.document_id[:8]}…  "
            f"checksum={checksum[:12]}…"
        )
        return doc
