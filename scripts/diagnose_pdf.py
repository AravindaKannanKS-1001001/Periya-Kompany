#!/usr/bin/env python3
"""
diagnose_pdf.py — fast PDF corruption audit without running the full pipeline.

Usage:
    python scripts/diagnose_pdf.py path/to/file.pdf

What it checks:
  1. Body text quality (U+FFFD in PyMuPDF text — for tofu/glyph corruption)
  2. CID-font table corruption (font-type inspection — the main industrial PDF failure)
  3. Which route the pipeline will choose
  4. Recommended chunk size for Docling memory safety

No Docling, no OCR, no model loading — just PyMuPDF. Runs in seconds.
"""

import sys

try:
    import pymupdf as fitz          # PyMuPDF >= 1.24, canonical name
except ImportError:
    import fitz                     # older PyMuPDF
    if not hasattr(fitz, "open"):
        raise ImportError(
            "The wrong 'fitz' package is installed. Run:\n"
            "  pip uninstall -y fitz frontend PyMuPDF\n"
            "  pip install --upgrade PyMuPDF"
        )


def diagnose(path: str) -> None:
    print(f"\n{'='*60}")
    print(f"PDF DIAGNOSIS: {path}")
    print(f"{'='*60}\n")

    pdf = fitz.open(path)
    n_pages = len(pdf)
    import os
    file_mb = os.path.getsize(path) / (1024 * 1024)
    print(f"Pages : {n_pages}")
    print(f"Size  : {file_mb:.1f} MB\n")

    # --- Body text pass (U+FFFD in PyMuPDF text) ---
    total_chars = 0
    total_fffd = 0
    scanned_pages = []

    for i, page in enumerate(pdf):
        text = page.get_text("text") or ""
        total_chars += len(text)
        total_fffd += text.count("\uFFFD")
        if len(text.strip()) < 50:
            scanned_pages.append(i + 1)

    body_ratio = total_fffd / max(total_chars, 1)
    print("BODY TEXT (PyMuPDF get_text)")
    print(f"  Total chars  : {total_chars:,}")
    print(f"  U+FFFD chars : {total_fffd}  (ratio {body_ratio:.4f})")
    if scanned_pages:
        print(f"  Scanned pages: {scanned_pages}")
    else:
        print(f"  Scanned pages: none")

    # --- CID font table corruption (structural detection) ---
    print("\nCID-FONT TABLE CORRUPTION (font-type inspection)")
    table_pages = []
    cid_corrupt_pages = []

    for i, page in enumerate(pdf):
        page_num = i + 1
        try:
            drawings = page.get_drawings()
            line_count = sum(
                1
                for d in drawings
                for item in d.get("items", [])
                if item[0] in ("l", "re")
            )
            has_table = line_count >= 4
        except Exception:
            has_table = False

        if not has_table:
            continue
        table_pages.append(page_num)

        try:
            fonts = page.get_fonts(full=False)
        except Exception:
            continue

        for ft in fonts:
            font_type = ft[2] if len(ft) > 2 else ""
            font_name = ft[3] if len(ft) > 3 else ""
            if "Type0" in font_type or "CIDFont" in font_type:
                cid_corrupt_pages.append(page_num)
                print(f"  Page {page_num}: Type0/CID font '{font_name}' on table page -> will corrupt")
                break

    if not table_pages:
        print("  No table pages detected")
    else:
        corrupt_frac = len(cid_corrupt_pages) / n_pages
        print(f"  Table pages     : {len(table_pages)}")
        print(f"  CID-corrupt pages: {len(cid_corrupt_pages)} ({corrupt_frac:.1%} of doc)")
        if cid_corrupt_pages:
            print(f"  WARNING: Docling will produce U+FFFD in table cells on these pages.")
            print(f"     Mistral OCR is required to recover the correct values.")

    # --- Memory estimate ---
    avg_images = sum(len(page.get_images()) for page in pdf) / n_pages
    estimated_ram_gb = n_pages * 0.05 * (1 + avg_images * 0.3)
    chunk_rec = 2 if estimated_ram_gb > 4 else (5 if estimated_ram_gb > 2 else 10)
    print(f"\nMEMORY (Docling full-doc estimate)")
    print(f"  Avg images/page : {avg_images:.1f}")
    print(f"  Peak estimate   : ~{estimated_ram_gb:.1f} GB")
    print(f"  Recommended DOCLING_PAGE_CHUNK_SIZE: {chunk_rec}")

    # --- Routing recommendation ---
    is_fully_scanned = len(scanned_pages) == n_pages
    cid_doc_frac = len(cid_corrupt_pages) / max(n_pages, 1)
    has_cid_corruption = cid_doc_frac >= 0.05
    has_body_corruption = body_ratio > 0.03

    print("\nROUTING PREDICTION")
    if is_fully_scanned:
        print("  -> OCR  (fully scanned document)")
    elif has_cid_corruption or has_body_corruption:
        print("  -> MISTRAL or HYBRID_MISTRAL  (corruption detected)")
        print("    Required: MISTRAL_ENABLED=true and MISTRAL_API_KEY in .env")
    else:
        print("  -> DOCLING  (clean native text)")

    pdf.close()
    print(f"\n{'='*60}\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/diagnose_pdf.py path/to/file.pdf")
        sys.exit(1)
    diagnose(sys.argv[1])
