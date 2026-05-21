"""Phase 5 — Vector store interface (pgvector / Weaviate target)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseVectorStore(ABC):

    @abstractmethod
    def upsert(self, doc_id: str, embedding: list[float], metadata: dict[str, Any]) -> None:
        """Store or update an embedding with its metadata payload."""
        ...

    @abstractmethod
    def query(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filter_metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        ANN search. Returns top_k results sorted by similarity.
        Each result includes the original metadata and a distance score.
        """
        ...

    @abstractmethod
    def delete(self, doc_id: str) -> bool:
        """Remove a vector by document ID."""
        ...
