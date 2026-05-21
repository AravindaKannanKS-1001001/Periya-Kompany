"""
Phase 4 — HITL data models.

These models define the contract between the automated pipeline and the
human review dashboard. They are intentionally simple at this stage —
the full schema will be formalised when the React dashboard is built.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
import uuid


class ValidationStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CORRECTED = "corrected"
    AUTO_APPROVED = "auto_approved"


class FieldConfidence(str, Enum):
    HIGH = "high"       # > 0.85 — candidate for auto-approval
    LOW = "low"         # 0.5–0.85 — requires review
    FLAGGED = "flagged" # < 0.5 or anomaly detected — mandatory review


class ValidationTask(BaseModel):
    """Represents a single document / product record waiting for HITL review."""
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    document_id: str
    product_candidate: str = ""
    fields: dict[str, Any] = Field(default_factory=dict)
    field_confidences: dict[str, FieldConfidence] = Field(default_factory=dict)
    status: ValidationStatus = ValidationStatus.PENDING
    assigned_reviewer: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None
    source_document_path: str = ""


class HumanCorrection(BaseModel):
    """A single field correction submitted by a reviewer."""
    correction_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    field_name: str
    original_value: Any = None
    corrected_value: Any
    reviewer_id: str
    correction_note: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ApprovalDecision(BaseModel):
    """Final approval or rejection decision for a ValidationTask."""
    decision_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task_id: str
    decision: ValidationStatus
    reviewer_id: str
    corrections: list[HumanCorrection] = Field(default_factory=list)
    decision_note: str = ""
    decided_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
