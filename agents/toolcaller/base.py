"""Phase 9 — Tool caller interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BaseToolCaller(ABC):

    @abstractmethod
    def call(self, tool_name: str, args: dict[str, Any]) -> Any:
        """
        Invoke a registered tool by name with the given arguments.
        Tools include: calc_engine, retriever, product_store, external APIs.
        """
        ...

    @abstractmethod
    def register_tool(self, name: str, callable_fn) -> None:
        """Register a callable as a named tool available to agents."""
        ...
