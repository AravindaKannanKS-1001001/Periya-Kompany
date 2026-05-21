"""Phase 5 — Full-text + faceted search interface (Elasticsearch target)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseSearchIndex(ABC):

    @abstractmethod
    def index(self, doc_id: str, document: dict[str, Any]) -> None:
        """Index a product document for full-text + faceted search."""
        ...

    @abstractmethod
    def search(
        self,
        query: str,
        filters: dict[str, Any] | None = None,
        top_k: int = 20,
    ) -> list[dict[str, Any]]:
        """Full-text search with optional field filters."""
        ...

    @abstractmethod
    def delete(self, doc_id: str) -> bool:
        ...
