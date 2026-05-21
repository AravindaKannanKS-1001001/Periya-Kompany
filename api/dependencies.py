"""
FastAPI dependency injection helpers.
The pipeline is expensive to initialise (Docling model load), so it is
constructed once per process and re-used across requests.
"""

from __future__ import annotations

import functools
from ingestion.config.settings import get_settings, IngestionSettings
from ingestion.pipelines.ingestion_pipeline import IngestionPipeline


@functools.lru_cache(maxsize=1)
def get_pipeline() -> IngestionPipeline:
    """Singleton pipeline instance for the API process."""
    return IngestionPipeline()


def get_config() -> IngestionSettings:
    return get_settings()
