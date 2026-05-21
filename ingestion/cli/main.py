"""
Typer-based CLI for the ingestion pipeline.

Commands:
  ingest          Full pipeline — PDF → UnifiedDocument + artifacts
  inspect         Stage 2 only — print DocumentProfile
  route           Stage 2+3 — print ExtractionPlan
  extract         Stage 2-4 — print ExtractedContent summary
  doctor          Environment health check
  validate-config Validate current configuration

Usage:
  python -m ingestion ingest datasheet.pdf
  python -m ingestion ingest datasheet.pdf --json-only --verbose
  python -m ingestion doctor
  python -m ingestion validate-config
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.pretty import pprint

app = typer.Typer(
    name="ingestion",
    help="[bold cyan]Phase 1 Ingestion Pipeline[/] — PDF → UnifiedDocument",
    rich_markup_mode="rich",
    no_args_is_help=True,
)
console = Console()


# ------------------------------------------------------------------
# ingest
# ------------------------------------------------------------------

@app.command()
def ingest(
    pdf: Path = typer.Argument(..., help="Path to the PDF file to ingest"),
    output_dir: Optional[Path] = typer.Option(None, "--output-dir", "-o",
        help="Override OUTPUT_DIR from config"),
    json_only: bool = typer.Option(False, "--json-only",
        help="Save JSON artifact only (skip Markdown)"),
    markdown_only: bool = typer.Option(False, "--markdown-only",
        help="Save Markdown artifact only (skip JSON)"),
    disable_ocr: bool = typer.Option(False, "--disable-ocr",
        help="Force-disable OCR even when router would request it"),
    force_mistral: bool = typer.Option(False, "--force-mistral",
        help="Enable Mistral OCR for this run (requires MISTRAL_API_KEY)"),
    disable_mistral: bool = typer.Option(False, "--disable-mistral",
        help="Disable Mistral OCR for this run even if MISTRAL_ENABLED=true"),
    verbose: bool = typer.Option(False, "--verbose", "-v",
        help="Set log level to DEBUG"),
    config_file: Optional[Path] = typer.Option(None, "--config",
        help="Path to a .env config file (overrides project .env)"),
) -> None:
    """Run the full ingestion pipeline on a PDF."""
    _bootstrap(verbose=verbose, config_file=config_file)

    from ingestion.config.settings import get_settings, IngestionSettings
    cfg = get_settings()

    overrides: dict = {}
    if output_dir:
        overrides["output_dir"] = output_dir
    if json_only:
        overrides["save_markdown"] = False
    if markdown_only:
        overrides["save_json"] = False
    if disable_ocr:
        overrides["ocr_enabled"] = False
    if force_mistral:
        overrides["mistral_enabled"] = True
    if disable_mistral:
        overrides["mistral_enabled"] = False
    if verbose:
        overrides["log_level"] = "DEBUG"

    if overrides:
        cfg = IngestionSettings(**{**cfg.model_dump(), **overrides})

    from ingestion.pipelines.ingestion_pipeline import IngestionPipeline
    pipeline = IngestionPipeline(config=cfg, output_dir=cfg.output_dir)

    try:
        unified = pipeline.run(pdf)
        console.print(f"\n[bold green]Done.[/] document_id=[cyan]{unified.document_id}[/]")
    except FileNotFoundError as exc:
        console.print(f"[bold red]Error:[/] {exc}")
        raise typer.Exit(1)
    except Exception as exc:
        console.print(f"[bold red]Pipeline failed:[/] {exc}")
        raise typer.Exit(2)


# ------------------------------------------------------------------
# inspect
# ------------------------------------------------------------------

@app.command()
def inspect(
    pdf: Path = typer.Argument(..., help="PDF file to inspect"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run Stage 1–2 only and print the DocumentProfile."""
    _bootstrap(verbose=verbose)
    from ingestion.connectors.pdf_connector import PDFConnector
    from ingestion.inspectors.pdf_inspector import PDFInspector

    raw = PDFConnector().acquire(pdf)
    profile = PDFInspector().inspect(raw)
    pprint(profile.model_dump())


# ------------------------------------------------------------------
# route
# ------------------------------------------------------------------

@app.command()
def route(
    pdf: Path = typer.Argument(..., help="PDF file to route"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run Stage 1–3 only and print the ExtractionPlan."""
    _bootstrap(verbose=verbose)
    from ingestion.connectors.pdf_connector import PDFConnector
    from ingestion.inspectors.pdf_inspector import PDFInspector
    from ingestion.routers.extraction_router import ExtractionRouter

    raw = PDFConnector().acquire(pdf)
    profile = PDFInspector().inspect(raw)
    plan = ExtractionRouter().plan(raw, profile)
    pprint(plan.model_dump())


# ------------------------------------------------------------------
# extract
# ------------------------------------------------------------------

@app.command()
def extract(
    pdf: Path = typer.Argument(..., help="PDF file to extract"),
    verbose: bool = typer.Option(False, "--verbose", "-v"),
) -> None:
    """Run Stage 1–4 and print an ExtractedContent summary."""
    _bootstrap(verbose=verbose)
    from ingestion.config.settings import get_settings
    from ingestion.connectors.pdf_connector import PDFConnector
    from ingestion.inspectors.pdf_inspector import PDFInspector
    from ingestion.routers.extraction_router import ExtractionRouter
    from ingestion.extractors.docling_extractor import DoclingExtractor
    from ingestion.extractors.ocr_extractor import OCRExtractor
    from ingestion.models.extraction_plan import ExtractionStrategy

    cfg = get_settings()
    raw = PDFConnector().acquire(pdf)
    profile = PDFInspector().inspect(raw)
    plan = ExtractionRouter().plan(raw, profile)

    if plan.strategy == ExtractionStrategy.OCR:
        content = OCRExtractor(config=cfg).extract(raw, plan.ocr_pages)
    else:
        content = DoclingExtractor(config=cfg).extract(raw)

    console.print(f"Blocks: {len(content.text_blocks)}  Tables: {len(content.tables)}")
    console.print(f"Source: {content.extraction_source}  Chars: {len(content.raw_text):,}")
    if content.warnings:
        console.print(f"[yellow]Warnings:[/] {content.warnings}")


# ------------------------------------------------------------------
# doctor
# ------------------------------------------------------------------

@app.command()
def doctor(
    output_dir: Optional[Path] = typer.Option(None, "--output-dir"),
) -> None:
    """Run environment health checks."""
    from ingestion.health.doctor import run_doctor
    report = run_doctor(output_dir=output_dir)
    report.print()
    if not report.ok:
        raise typer.Exit(1)


# ------------------------------------------------------------------
# validate-config
# ------------------------------------------------------------------

@app.command(name="validate-config")
def validate_config() -> None:
    """Validate the active configuration and print all resolved values."""
    try:
        from ingestion.config.settings import get_settings
        cfg = get_settings()
        console.print("[bold green]Configuration valid.[/]")
        console.print_json(cfg.model_dump_json(indent=2))
    except Exception as exc:
        console.print(f"[bold red]Configuration invalid:[/] {exc}")
        raise typer.Exit(1)


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------

def _bootstrap(verbose: bool = False, config_file: Optional[Path] = None) -> None:
    """Apply early config overrides before any pipeline code runs."""
    import os
    if config_file and config_file.exists():
        os.environ.setdefault("ENV_FILE", str(config_file))
    from ingestion.utils.logging_utils import configure_logging
    configure_logging(level="DEBUG" if verbose else "INFO")
