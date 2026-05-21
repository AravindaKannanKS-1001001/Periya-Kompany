"""Phase 5 — Structured storage interface (PostgreSQL target)."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any, Optional


class BaseDocumentStore(ABC):

    @abstractmethod
    def upsert_product(self, product_id: str, record: dict[str, Any]) -> None:
        """Insert or update a verified product record."""
        ...

    @abstractmethod
    def get_product(self, product_id: str) -> Optional[dict[str, Any]]:
        """Retrieve a single product record by ID."""
        ...

    @abstractmethod
    def list_products(
        self, vendor: str | None = None, limit: int = 100, offset: int = 0
    ) -> list[dict[str, Any]]:
        """List products with optional vendor filter."""
        ...

    @abstractmethod
    def delete_product(self, product_id: str) -> bool:
        """Soft or hard delete; returns True if a record was found."""
        ...
