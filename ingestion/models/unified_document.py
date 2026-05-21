"""
Stage 6 output — the final Phase 1 artifact.

UnifiedDocument is the contract between Phase 1 (ingestion) and all
downstream phases (extraction, normalization, HITL, RAG, recommendation).

Schema is intentionally wide and lossless: future phases cherry-pick what
they need. Do not trim fields from this model to satisfy a current consumer.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional
from pydantic import BaseModel, Field


class ProcessingTraceEntry(BaseModel):
    stage: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str                   # "success" | "warning" | "error" | "skipped"
    notes: Optional[str] = None
    duration_ms: Optional[float] = None


class UnifiedDocument(BaseModel):
    document_id: str
    source_type: str = "pdf"
    schema_version: str = "1.0.0"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    # Source provenance — kept here so any downstream service can re-fetch the source
    metadata: dict[str, Any] = Field(default_factory=dict)

    # DocumentProfile serialised to dict — routing context for future re-processing
    profile: dict[str, Any] = Field(default_factory=dict)

    # Page-ordered content. Each entry mirrors PageContent model structure.
    pages: list[dict[str, Any]] = Field(default_factory=list)

    # Flat indexes for fast downstream access (duplicated from pages for convenience)
    raw_text: str = ""
    tables: list[dict[str, Any]] = Field(default_factory=list)
    images: list[dict[str, Any]] = Field(default_factory=list)

    # Full audit trail of every pipeline stage that touched this document
    processing_trace: list[dict[str, Any]] = Field(default_factory=list)
