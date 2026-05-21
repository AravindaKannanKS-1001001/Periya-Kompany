#!/usr/bin/env python
"""
Convenience runner — alternative to 'python -m ingestion ingest'.
Useful when the package isn't installed and you just want to run the pipeline
directly from the repo root.

Usage:
  python scripts/run_pipeline.py path/to/file.pdf
  python scripts/run_pipeline.py path/to/file.pdf --output-dir /tmp/out
"""

import sys
from pathlib import Path

# Ensure the repo root is on the path when run as a script
repo_root = Path(__file__).parent.parent
if str(repo_root) not in sys.path:
    sys.path.insert(0, str(repo_root))

from ingestion.cli.main import app

if __name__ == "__main__":
    # Rewrite argv so Typer sees 'ingest' as the command
    if len(sys.argv) >= 2 and not sys.argv[1].startswith("-") and sys.argv[1] != "ingest":
        sys.argv.insert(1, "ingest")
    app()
