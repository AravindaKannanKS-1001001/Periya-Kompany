"""Phase 9 — Multi-step planner agent interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Any


class BasePlannerAgent(ABC):

    @abstractmethod
    def plan(self, goal: str, context: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Decompose a high-level engineering goal into a sequence of tool calls.
        Returns a list of steps: [{tool: str, args: dict, description: str}]
        """
        ...
