# ============================================================
# Agentic Automator — Bootstrap (Windows PowerShell)
# Usage: .\scripts\bootstrap.ps1 [-WithOCR] [-WithAPI]
# ============================================================

param(
    [switch]$WithOCR,
    [switch]$WithAPI
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "========================================"
Write-Host "  Agentic Automator - Bootstrap"
Write-Host "========================================"
Write-Host ""

# --- Python check
$pyVer = python --version 2>&1
Write-Host "Python: $pyVer"

# --- Virtual environment
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment..."
    python -m venv .venv
}
& ".venv\Scripts\Activate.ps1"
Write-Host "Virtual environment: activated"

# --- Core install
Write-Host ""
Write-Host "Installing core dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -e ".[dev]"
Write-Host "Core dependencies installed."

# --- Optional OCR
if ($WithOCR) {
    Write-Host ""
    Write-Host "Installing PaddleOCR..."
    pip install --quiet paddlepaddle paddleocr
    Write-Host "PaddleOCR installed."
}

# --- Optional API
if ($WithAPI) {
    Write-Host ""
    Write-Host "Installing FastAPI..."
    pip install --quiet -e ".[api]"
    Write-Host "FastAPI installed."
}

# --- .env setup
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host ""
    Write-Host ".env created from .env.example — edit to customise."
}

# --- Run doctor
Write-Host ""
Write-Host "Running environment health check..."
python -m ingestion doctor

Write-Host ""
Write-Host "Bootstrap complete."
Write-Host ""
Write-Host "  Run a test:  python -m ingestion ingest path\to\file.pdf"
Write-Host "  Doctor:      python -m ingestion doctor"
Write-Host "  API:         make api  (or: uvicorn api.main:app --reload)"
Write-Host ""
