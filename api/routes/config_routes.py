"""GET /config — return the active configuration."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from api.dependencies import get_config
from ingestion.config.settings import IngestionSettings

router = APIRouter(tags=["config"])


@router.get("/config")
async def get_active_config(cfg: IngestionSettings = Depends(get_config)) -> dict:
    """Return all resolved configuration values."""
    return cfg.model_dump()
