"""Phase 7 — Product comparison interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseComparator(ABC):

    @abstractmethod
    def compare(
        self, products: list[dict[str, Any]], fields: list[str] | None = None
    ) -> dict[str, Any]:
        """
        Produce a side-by-side comparison table for the given products.
        If fields is None, compare all shared fields.
        Returns: {fields: [...], rows: [{product: ..., values: [...]}]}
        """
        ...
