"""Phase 7 — Recommendation explainer interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseExplainer(ABC):

    @abstractmethod
    def explain(
        self,
        product: dict[str, Any],
        constraints: dict[str, Any],
        rank_score: float,
    ) -> str:
        """
        Generate a natural-language explanation of why this product was recommended
        or why it falls short of constraints.
        """
        ...
