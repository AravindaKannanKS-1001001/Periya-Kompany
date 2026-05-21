"""Phase 8 — Query parser interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedQuery:
    original: str
    intent: str          # "find_product" | "lookup_spec" | "compare" | "calculate"
    entities: dict[str, Any] = field(default_factory=dict)
    filters: dict[str, Any] = field(default_factory=dict)


class BaseQueryParser(ABC):

    @abstractmethod
    def parse(self, query: str) -> ParsedQuery:
        """
        Parse a natural-language query into structured intent + entities.
        Used to route to the appropriate retrieval or calculation path.
        """
        ...
