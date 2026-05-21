"""Phase 4 — Reviewer interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from hitl.models.tasks import ValidationTask, ApprovalDecision


class BaseReviewer(ABC):

    @abstractmethod
    def get_pending_tasks(self, limit: int = 50) -> list[ValidationTask]:
        """Return tasks awaiting review, ordered by priority."""
        ...

    @abstractmethod
    def submit_decision(self, decision: ApprovalDecision) -> None:
        """Persist a reviewer's decision and trigger downstream writes."""
        ...
