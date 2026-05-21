"""Phase 6 — Compatibility validation interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseCompatibilityValidator(ABC):

    @abstractmethod
    def validate(
        self, product_a: dict[str, Any], product_b: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Determine whether two products (e.g. lens + sensor) are compatible.
        Returns a dict with: compatible (bool), reasons (list[str]), score (float).
        """
        ...
