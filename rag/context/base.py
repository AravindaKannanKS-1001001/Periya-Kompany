"""Phase 8 — Context builder interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from rag.retrieval.base import RetrievedChunk


class BaseContextBuilder(ABC):

    @abstractmethod
    def build(
        self,
        query: str,
        chunks: list[RetrievedChunk],
        max_tokens: int = 4096,
    ) -> str:
        """
        Assemble retrieved chunks into an LLM-ready context string.
        Must preserve source citations for grounded answers.
        """
        ...
