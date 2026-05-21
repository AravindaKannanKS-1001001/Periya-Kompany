#!/usr/bin/env bash
# ============================================================
# Agentic Automator — Bootstrap (Linux / macOS / WSL)
# Usage: ./scripts/bootstrap.sh [--with-ocr] [--with-api]
# ============================================================

set -euo pipefail

WITH_OCR=false
WITH_API=false

for arg in "$@"; do
  case $arg in
    --with-ocr) WITH_OCR=true ;;
    --with-api) WITH_API=true ;;
  esac
done

echo ""
echo "========================================"
echo "  Agentic Automator — Bootstrap"
echo "========================================"
echo ""

# --- Python version check
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python: $python_version"

# --- Virtual environment
if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python3 -m venv .venv
fi
source .venv/bin/activate
echo "Virtual environment: activated"

# --- Core install
echo ""
echo "Installing core dependencies..."
pip install --quiet --upgrade pip
pip install --quiet -e ".[dev]"
echo "Core dependencies installed."

# --- Optional OCR
if [ "$WITH_OCR" = true ]; then
  echo ""
  echo "Installing PaddleOCR..."
  pip install --quiet paddlepaddle paddleocr
  echo "PaddleOCR installed."
fi

# --- Optional API
if [ "$WITH_API" = true ]; then
  echo ""
  echo "Installing FastAPI..."
  pip install --quiet -e ".[api]"
  echo "FastAPI installed."
fi

# --- .env setup
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ""
  echo ".env created from .env.example — edit to customise."
fi

# --- Run doctor
echo ""
echo "Running environment health check..."
python -m ingestion doctor

echo ""
echo "Bootstrap complete."
echo ""
echo "  Run a test:  python -m ingestion ingest path/to/file.pdf"
echo "  Doctor:      python -m ingestion doctor"
echo "  API:         make api"
echo ""
