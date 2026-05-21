"""Phase 6 — FoV and optics calculation interface."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class FoVResult:
    horizontal_deg: float
    vertical_deg: float
    diagonal_deg: float
    working_distance_mm: float


class BaseFoVCalculator(ABC):

    @abstractmethod
    def calculate_fov(
        self,
        sensor_width_mm: float,
        sensor_height_mm: float,
        focal_length_mm: float,
        working_distance_mm: float,
    ) -> FoVResult:
        """Calculate field-of-view given sensor dimensions, focal length, and WD."""
        ...

    @abstractmethod
    def calculate_depth_of_view(
        self,
        pixel_size_um: float,
        f_number: float,
        magnification: float,
    ) -> float:
        """Return depth of view in mm."""
        ...
