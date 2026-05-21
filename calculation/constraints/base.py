"""Phase 6 — Constraint engine interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ConstraintResult:
    passed: bool
    score: float         # 0.0–1.0; 1.0 = perfect fit
    violations: list[str] = field(default_factory=list)
    marginal_fields: list[str] = field(default_factory=list)


class BaseConstraintEngine(ABC):

    @abstractmethod
    def evaluate(
        self,
        product: dict[str, Any],
        constraints: dict[str, Any],
    ) -> ConstraintResult:
        """
        Check whether a product satisfies a set of user-defined constraints.
        Constraints are arbitrary key→value requirements (e.g. min_fov_deg=120).
        """
        ...
