"""Phase 7 — Product ranker interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseRanker(ABC):

    @abstractmethod
    def rank(
        self,
        candidates: list[dict[str, Any]],
        constraints: dict[str, Any],
        top_n: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Rank candidate products against user constraints.
        Returns the top_n candidates with an added 'rank_score' field.
        """
        ...
