"""
Phase 3 — BaseDeduplicator interface.

Resolves conflicts when the same product appears in multiple documents
or when a document is re-ingested with corrections.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseDeduplicator(ABC):

    @abstractmethod
    def deduplicate(
        self,
        existing: dict[str, Any],
        incoming: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Merge two records for the same product.
        The incoming record may have higher confidence on some fields;
        the existing record may be human-verified.
        Returns the merged canonical record.
        """
        ...
