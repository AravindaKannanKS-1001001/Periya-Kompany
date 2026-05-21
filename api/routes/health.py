"""GET /health — lightweight liveness probe."""
from __future__ import annotations

from datetime import datetime, timezone
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "service": "ingestion-api",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/deep")
async def health_deep() -> dict:
    """Full environment health check — runs the doctor."""
    from ingestion.health.doctor import run_doctor
    report = run_doctor()
    return {
        "ok": report.ok,
        "checks": [
            {"name": r.name, "status": r.status, "message": r.message}
            for r in report.results
        ],
    }
