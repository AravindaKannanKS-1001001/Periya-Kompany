"""
Phase 3 — BaseSchemaMapper interface.

Maps vendor-specific parameter names to the canonical schema.
Example: "FoV", "Field of View", "FOV angle" → field_of_view_deg
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseSchemaMapper(ABC):

    @abstractmethod
    def map(self, vendor_name: str) -> str | None:
        """
        Return the canonical field name for a vendor-specific parameter name,
        or None if no mapping exists.
        """
        ...

    @abstractmethod
    def register(self, vendor_name: str, canonical_name: str) -> None:
        """Add or update a mapping at runtime."""
        ...
