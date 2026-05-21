"""
Stage 1 output — produced by PDFConnector.
Represents the raw, unprocessed source file before any analysis.
"""

import uuid
from datetime import datetime, timezone
from pydantic import BaseModel, Field


class RawDocument(BaseModel):
    document_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source_path: str
    source_type: str = "pdf"
    checksum: str          # SHA-256 of the raw file bytes
    file_size: int         # bytes
    mime_type: str
    ingestion_timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    model_config = {"frozen": True}
