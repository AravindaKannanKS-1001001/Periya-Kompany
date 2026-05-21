"""
Phase 3 — BaseNormalizer interface.

Converts raw extracted parameter records into canonical units and
a consistent vocabulary. Uses `pint` for unit conversion in P3 implementation.

Examples:
  120 fps → 120 Hz
  1/2.3"  → 7.75 mm (sensor diagonal)
  f=16 mm → focal_length_mm=16
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class BaseNormalizer(ABC):

    @abstractmethod
    def normalize(self, parameter_name: str, raw_value: str, unit_hint: str = "") -> dict[str, Any]:
        """
        Normalise a single raw parameter value.

        Returns a dict with at minimum:
          canonical_value: float | str
          canonical_unit:  str
          confidence:      float   (1.0 = exact conversion, <1 = heuristic)
          method:          str     ("unit_conversion" | "lookup" | "regex" | "unknown")
        """
        ...

    @abstractmethod
    def supported_parameters(self) -> list[str]:
        """Parameter names this normalizer handles."""
        ...
