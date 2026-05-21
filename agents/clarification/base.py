"""Phase 9 — Clarification agent interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseClarificationAgent(ABC):

    @abstractmethod
    def needs_clarification(self, query: str, context: dict[str, Any]) -> bool:
        """Return True if the query is ambiguous and a follow-up is needed."""
        ...

    @abstractmethod
    def generate_question(self, query: str, context: dict[str, Any]) -> str:
        """Generate a targeted follow-up question to resolve ambiguity."""
        ...
