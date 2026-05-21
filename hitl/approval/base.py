"""Phase 4 — Approval workflow interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from hitl.models.tasks import ValidationTask, ApprovalDecision


class BaseApprovalWorkflow(ABC):

    @abstractmethod
    def auto_approve(self, task: ValidationTask) -> bool:
        """
        Determine if a task qualifies for automatic approval
        (all fields at HIGH confidence with no anomalies flagged).
        """
        ...

    @abstractmethod
    def route_to_reviewer(self, task: ValidationTask) -> str:
        """
        Assign a reviewer ID. May implement round-robin, load-balancing,
        or expertise-based routing.
        """
        ...
