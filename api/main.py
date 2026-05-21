"""
FastAPI application — Phase 1 Ingestion API.

Endpoints:
  POST /ingest       Full pipeline → UnifiedDocument JSON
  POST /inspect      Stage 1–2 → DocumentProfile
  POST /route        Stage 1–3 → ExtractionPlan
  POST /validate     Validate PDF without ingesting
  GET  /health       Liveness probe
  GET  /health/deep  Full environment health check
  GET  /config       Active configuration

Start the server:
  uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

Or via Makefile:
  make api
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes.health import router as health_router
from api.routes.ingest import router as ingest_router
from api.routes.config_routes import router as config_router

app = FastAPI(
    title="Agentic Automator — Ingestion API",
    description=(
        "Phase 1: PDF ingestion pipeline. "
        "Accepts PDFs, returns UnifiedDocument artifacts."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — open for development; lock down in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(ingest_router)
app.include_router(config_router)


@app.on_event("startup")
async def on_startup() -> None:
    from ingestion.utils.logging_utils import configure_logging
    from ingestion.config.settings import get_settings
    cfg = get_settings()
    configure_logging(level=cfg.log_level, log_file=cfg.log_file,
                      structured=cfg.structured_logging)
