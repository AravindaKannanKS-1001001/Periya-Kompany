"""
Phase 2 — BaseParameterExtractor interface.

Implementors receive a UnifiedDocument and emit a list of extracted
parameter records. Each record is a key-value pair with a source reference,
confidence score, and raw span. No normalisation happens here — that is P3.

Concrete implementations to be built in Phase 2:
  - LLMParameterExtractor    (prompt-based extraction via hosted LLM)
  - RegexParameterExtractor  (fast rule-based fallback for well-known formats)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ParameterRecord:
    """
    Intermediate representation of a single extracted parameter.
    Not a Pydantic model yet — schema will be formalised in Phase 2.
    """
    __slots__ = ("parameter_name", "raw_value", "unit_hint", "source_block_id",
                 "page_number", "confidence", "extraction_method")

    def __init__(
        self,
        parameter_name: str,
        raw_value: str,
        unit_hint: str = "",
        source_block_id: str = "",
        page_number: int = 0,
        confidence: float = 0.0,
        extraction_method: str = "unknown",
    ) -> None:
        self.parameter_name = parameter_name
        self.raw_value = raw_value
        self.unit_hint = unit_hint
        self.source_block_id = source_block_id
        self.page_number = page_number
        self.confidence = confidence
        self.extraction_method = extraction_method

    def to_dict(self) -> dict[str, Any]:
        return {s: getattr(self, s) for s in self.__slots__}


class BaseParameterExtractor(ABC):
    """
    Contract for Phase 2 parameter extractors.
    Input:  UnifiedDocument (dict or model — both must be supported)
    Output: list[ParameterRecord]
    """

    @abstractmethod
    def extract(self, document: dict[str, Any]) -> list[ParameterRecord]:
        """
        Extract domain parameters from the UnifiedDocument.
        Must be deterministic and side-effect free.
        """
        ...

    @abstractmethod
    def supported_parameter_names(self) -> list[str]:
        """
        Return the list of parameter names this extractor can produce.
        Used by the extraction registry to route documents to capable extractors.
        """
        ...
