"""
Phase 2 — BaseProductIdentifier interface.

Identifies the product(s) described in a UnifiedDocument.
A single datasheet may describe one product or a product family.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProductCandidate:
    product_name: str
    model_number: str = ""
    vendor: str = ""
    confidence: float = 0.0
    source_page: int = 0
    evidence: list[str] = field(default_factory=list)  # supporting text spans


class BaseProductIdentifier(ABC):

    @abstractmethod
    def identify(self, document: dict[str, Any]) -> list[ProductCandidate]:
        """
        Return all product candidates found in the document.
        Ordered by confidence descending.
        """
        ...
