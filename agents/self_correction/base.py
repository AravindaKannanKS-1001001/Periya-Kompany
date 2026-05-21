"""Phase 9 — Self-correction agent interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseSelfCorrectionAgent(ABC):

    @abstractmethod
    def detect_gaps(self, result: dict[str, Any], goal: str) -> list[str]:
        """
        Identify missing parameters or unsatisfied constraints in a result.
        Returns a list of gap descriptions.
        """
        ...

    @abstractmethod
    def retry(
        self, gaps: list[str], context: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """
        Generate additional tool-call steps to fill detected gaps.
        Returns new steps in the same format as BasePlannerAgent.plan().
        """
        ...
