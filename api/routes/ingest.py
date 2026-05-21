"""
POST /ingest       — Full pipeline, returns UnifiedDocument JSON
POST /inspect      — Stage 1–2, returns DocumentProfile
POST /route        — Stage 1–3, returns ExtractionPlan
POST /validate     — Validate file without ingesting
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from api.dependencies import get_pipeline
from ingestion.pipelines.ingestion_pipeline import IngestionPipeline

router = APIRouter(tags=["ingestion"])

_MAX_UPLOAD_MB = 200


def _check_pdf(file: UploadFile) -> None:
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")


async def _save_upload(file: UploadFile) -> Path:
    content = await file.read()
    if len(content) > _MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds {_MAX_UPLOAD_MB} MB upload limit.",
        )
    tmp = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
    tmp.write(content)
    tmp.close()
    return Path(tmp.name)


@router.post("/ingest")
async def ingest_pdf(
    file: UploadFile = File(...),
    pipeline: IngestionPipeline = Depends(get_pipeline),
) -> JSONResponse:
    """Ingest a PDF and return the full UnifiedDocument as JSON."""
    _check_pdf(file)
    tmp_path = await _save_upload(file)
    try:
        unified = pipeline.run(tmp_path)
        return JSONResponse(content=unified.model_dump(mode="json"))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)


@router.post("/inspect")
async def inspect_pdf(file: UploadFile = File(...)) -> JSONResponse:
    """Run Stage 1–2 and return the DocumentProfile."""
    _check_pdf(file)
    tmp_path = await _save_upload(file)
    try:
        from ingestion.connectors.pdf_connector import PDFConnector
        from ingestion.inspectors.pdf_inspector import PDFInspector
        raw = PDFConnector().acquire(tmp_path)
        profile = PDFInspector().inspect(raw)
        return JSONResponse(content=profile.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)


@router.post("/route")
async def route_pdf(file: UploadFile = File(...)) -> JSONResponse:
    """Run Stage 1–3 and return the ExtractionPlan."""
    _check_pdf(file)
    tmp_path = await _save_upload(file)
    try:
        from ingestion.connectors.pdf_connector import PDFConnector
        from ingestion.inspectors.pdf_inspector import PDFInspector
        from ingestion.routers.extraction_router import ExtractionRouter
        raw = PDFConnector().acquire(tmp_path)
        profile = PDFInspector().inspect(raw)
        plan = ExtractionRouter().plan(raw, profile)
        return JSONResponse(content=plan.model_dump())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        tmp_path.unlink(missing_ok=True)


@router.post("/validate")
async def validate_pdf(file: UploadFile = File(...)) -> JSONResponse:
    """Validate that a file is a readable PDF without ingesting it."""
    _check_pdf(file)
    tmp_path = await _save_upload(file)
    try:
        import fitz
        doc = fitz.open(str(tmp_path))
        page_count = len(doc)
        doc.close()
        return JSONResponse(content={"valid": True, "page_count": page_count})
    except Exception as exc:
        return JSONResponse(content={"valid": False, "reason": str(exc)}, status_code=422)
    finally:
        tmp_path.unlink(missing_ok=True)
