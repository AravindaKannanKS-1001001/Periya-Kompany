"""
Phase 2 — BaseUnitExtractor interface.

Detects and parses the unit associated with a raw value string.
Example: "120 fps"  → value=120, unit="fps"
         "f/1.8"    → value=1.8, unit="f-number"
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ParsedUnit:
    raw: str          # original string, e.g. "120 fps"
    numeric: float    # parsed numeric component
    unit_symbol: str  # normalised symbol, e.g. "fps"
    canonical_unit: str  # target canonical form, e.g. "Hz" (populated by P3)


class BaseUnitExtractor(ABC):

    @abstractmethod
    def parse(self, raw_value: str) -> ParsedUnit | None:
        """
        Parse a raw string into a numeric + unit pair.
        Returns None if the string cannot be parsed.
        """
        ...

    @abstractmethod
    def can_handle(self, raw_value: str) -> bool:
        """Quick check before calling parse()."""
        ...
