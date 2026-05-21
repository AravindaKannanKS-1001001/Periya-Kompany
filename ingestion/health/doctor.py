"""
Doctor / healthcheck subsystem.

Reports the status of every runtime dependency so developers can
immediately see what is and isn't available in their environment.

  python -m ingestion doctor

Output: Rich table with PASS / WARN / FAIL per check.
"""

from __future__ import annotations

import importlib
from importlib import metadata
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from rich.console import Console
from rich.table import Table
from rich import box

console = Console()

_PASS = "[bold green]PASS[/]"
_WARN = "[bold yellow]WARN[/]"
_FAIL = "[bold red]FAIL[/]"


@dataclass
class CheckResult:
    name: str
    status: str       # "pass" | "warn" | "fail"
    message: str
    detail: str = ""


@dataclass
class DoctorReport:
    results: list[CheckResult] = field(default_factory=list)

    def add(self, result: CheckResult) -> None:
        self.results.append(result)

    @property
    def ok(self) -> bool:
        return all(r.status != "fail" for r in self.results)

    def print(self) -> None:
        tbl = Table(
            title="[bold cyan]Ingestion Pipeline — Doctor Report[/]",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold",
        )
        tbl.add_column("Check", style="bold", min_width=28)
        tbl.add_column("Status", justify="center", min_width=8)
        tbl.add_column("Message")

        for r in self.results:
            icon = {
                "pass": _PASS,
                "warn": _WARN,
                "fail": _FAIL,
            }.get(r.status, r.status)
            msg = r.message + (f"\n[dim]{r.detail}[/dim]" if r.detail else "")
            tbl.add_row(r.name, icon, msg)

        console.print(tbl)

        if self.ok:
            console.print("[bold green]All checks passed.[/]")
        else:
            fails = sum(1 for r in self.results if r.status == "fail")
            warns = sum(1 for r in self.results if r.status == "warn")
            console.print(
                f"[bold red]{fails} failure(s)[/]  [bold yellow]{warns} warning(s)[/]"
            )


# ------------------------------------------------------------------
# Individual check functions
# ------------------------------------------------------------------

def _check_import(pkg: str, display: str, required: bool = True) -> CheckResult:
    try:
        importlib.import_module(pkg)
        ver = ""
        try:
            ver = f" v{metadata.version(pkg)}"
        except Exception:
            pass
        return CheckResult(name=display, status="pass", message=f"Installed{ver}")
    except ImportError as exc:
        status = "fail" if required else "warn"
        hint = "pip install " + pkg.replace(".", "-")
        return CheckResult(name=display, status=status, message="Not installed",
                           detail=f"{exc}\n  → {hint}")


def _check_pymupdf() -> CheckResult:
    try:
        import fitz
        return CheckResult("PyMuPDF (fitz)", "pass", f"v{fitz.version[0]}")
    except ImportError:
        return CheckResult("PyMuPDF (fitz)", "fail", "Not installed",
                           "pip install PyMuPDF>=1.23.0")


def _check_docling() -> CheckResult:
    try:
        from docling.document_converter import DocumentConverter  # noqa: F401
        ver = metadata.version("docling")
        return CheckResult("Docling", "pass", f"v{ver}")
    except ImportError:
        return CheckResult("Docling", "fail", "Not installed", "pip install docling>=2.0.0")


def _check_paddleocr() -> CheckResult:
    try:
        import paddleocr  # noqa: F401
        return CheckResult("PaddleOCR", "pass", "Installed (OCR path available)")
    except ImportError:
        return CheckResult(
            "PaddleOCR", "warn",
            "Not installed — OCR path unavailable",
            "pip install paddlepaddle paddleocr  (only needed for scanned PDFs)",
        )


def _check_gpu() -> CheckResult:
    try:
        import paddle
        if paddle.device.is_compiled_with_cuda():
            return CheckResult("GPU / CUDA", "pass", "CUDA available via PaddlePaddle")
        return CheckResult("GPU / CUDA", "warn", "No CUDA — OCR will run on CPU")
    except Exception:
        return CheckResult("GPU / CUDA", "warn", "PaddlePaddle not installed — GPU unknown")


def _check_mistral() -> CheckResult:
    try:
        from mistralai import Mistral  # noqa: F401
        ver = metadata.version("mistralai")
        return CheckResult("Mistral OCR (mistralai)", "pass", f"v{ver} — Mistral OCR path available")
    except ImportError:
        return CheckResult(
            "Mistral OCR (mistralai)", "warn",
            "Not installed — Mistral OCR path unavailable",
            "pip install mistralai>=1.0.0  (only needed for corrupted native-text PDFs)",
        )


def _check_tesseract() -> CheckResult:
    path = shutil.which("tesseract")
    if path:
        return CheckResult("Tesseract (future)", "pass", f"Found at {path}")
    return CheckResult("Tesseract (future)", "warn", "Not in PATH — not needed for Phase 1")


def _check_output_dirs(output_dir: Path) -> list[CheckResult]:
    results = []
    subdirs = ["json", "markdown", "logs", "traces", "failed", "debug"]
    for sub in subdirs:
        p = output_dir / sub
        try:
            p.mkdir(parents=True, exist_ok=True)
            if os.access(p, os.W_OK):
                results.append(CheckResult(f"Output dir: {sub}/", "pass", str(p)))
            else:
                results.append(CheckResult(f"Output dir: {sub}/", "fail",
                                            "Not writable", str(p)))
        except Exception as exc:
            results.append(CheckResult(f"Output dir: {sub}/", "fail",
                                        "Cannot create", str(exc)))
    return results


def _check_env_vars() -> list[CheckResult]:
    results: list[CheckResult] = []
    optional_vars = [
        "OUTPUT_DIR", "LOG_LEVEL", "OCR_ENABLED", "OCR_LANG",
        "OCR_USE_GPU", "OCR_RENDER_SCALE", "DOCLING_ENABLE_TABLES",
        "MAX_PDF_SIZE_MB", "SAVE_MARKDOWN", "SAVE_JSON",
        "MISTRAL_ENABLED", "MISTRAL_API_KEY", "MISTRAL_MODEL",
        "TEXT_QUALITY_THRESHOLD", "REPLACEMENT_CHAR_THRESHOLD",
    ]
    for var in optional_vars:
        val = os.environ.get(var)
        if val:
            results.append(CheckResult(f"Env: {var}", "pass", val))
        else:
            results.append(CheckResult(f"Env: {var}", "warn", "Not set — using default"))
    return results


def _check_settings() -> CheckResult:
    try:
        from ingestion.config.settings import get_settings
        cfg = get_settings()
        return CheckResult(
            "IngestionSettings", "pass",
            f"Loaded — log_level={cfg.log_level}  ocr_enabled={cfg.ocr_enabled}",
        )
    except Exception as exc:
        return CheckResult("IngestionSettings", "fail", "Failed to load config", str(exc))


# ------------------------------------------------------------------
# Main runner
# ------------------------------------------------------------------

def run_doctor(output_dir: Path | None = None) -> DoctorReport:
    from ingestion.config.settings import get_settings
    cfg = get_settings()
    out_dir = output_dir or cfg.output_dir

    report = DoctorReport()

    # Core dependencies
    report.add(_check_pymupdf())
    report.add(_check_docling())
    report.add(_check_paddleocr())
    report.add(_check_mistral())
    report.add(_check_gpu())
    report.add(_check_import("pydantic", "Pydantic v2"))
    report.add(_check_import("pydantic_settings", "pydantic-settings"))
    report.add(_check_import("rich", "Rich"))
    report.add(_check_import("PIL", "Pillow"))
    report.add(_check_import("numpy", "NumPy"))
    report.add(_check_import("pandas", "Pandas", required=False))
    report.add(_check_import("typer", "Typer (CLI)"))
    report.add(_check_import("fastapi", "FastAPI", required=False))
    report.add(_check_tesseract())

    # Config + env
    report.add(_check_settings())

    # Output directories
    for r in _check_output_dirs(out_dir):
        report.add(r)

    return report
