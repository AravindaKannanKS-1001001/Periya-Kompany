"""Phase 8 — Retriever interface (hybrid vector + keyword)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class RetrievedChunk:
    chunk_id: str
    text: str
    score: float
    source_document_id: str
    page_number: int = 0
    metadata: dict = field(default_factory=dict)


class BaseRetriever(ABC):

    @abstractmethod
    def retrieve(
        self,
        query: str,
        top_k: int = 5,
        filters: dict | None = None,
    ) -> list[RetrievedChunk]:
        """
        Retrieve relevant chunks for a natural-language query.
        Implementations combine dense (vector) and sparse (BM25/ES) retrieval.
        """
        ...
