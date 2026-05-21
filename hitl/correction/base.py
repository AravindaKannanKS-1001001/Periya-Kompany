"""Phase 4 — Correction persistence interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from hitl.models.tasks import HumanCorrection


class BaseCorrectionStore(ABC):

    @abstractmethod
    def save(self, correction: HumanCorrection) -> None:
        """Persist a single field correction with full audit trail."""
        ...

    @abstractmethod
    def get_by_task(self, task_id: str) -> list[HumanCorrection]:
        """Retrieve all corrections for a given task."""
        ...

    @abstractmethod
    def correction_rate(self, field_name: str, window_days: int = 7) -> float:
        """
        Return the correction rate for a field over the past N days.
        Used to trigger extraction retraining when rate > 0.30.
        """
        ...
