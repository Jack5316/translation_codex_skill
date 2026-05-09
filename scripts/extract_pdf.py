#!/usr/bin/env python3
"""Inspect a PDF and emit a structured analysis.

Usage:
    python extract_pdf.py --analyze path/to/source.pdf [--out work/output/document_analysis.md]

Detects: page count, text-vs-scanned, sample text, image count, table-likely
regions, fonts, page dimensions. Writes a Markdown analysis the skill uses to
choose a processing route.

Dependencies: pypdf, pdfplumber. Falls back to pypdf-only if pdfplumber is
absent (table/image counts will be approximate).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from statistics import mean

try:
    import pdfplumber  # type: ignore
except ImportError:
    pdfplumber = None

try:
    from pypdf import PdfReader
except ImportError:
    print("pypdf required: pip install pypdf pdfplumber", file=sys.stderr)
    sys.exit(2)


def analyze(pdf_path: Path) -> dict:
    reader = PdfReader(str(pdf_path))
    n_pages = len(reader.pages)
    sizes = []
    text_chars_per_page = []
    image_count = 0
    fonts: set[str] = set()

    for page in reader.pages:
        box = page.mediabox
        sizes.append((float(box.width), float(box.height)))
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        text_chars_per_page.append(len(text))
        # font names live under /Resources/Font
        try:
            res = page.get("/Resources")
            if res and "/Font" in res:
                for f in res["/Font"].values():
                    bf = f.get("/BaseFont")
                    if bf:
                        fonts.add(str(bf))
        except Exception:
            pass

    table_count = 0
    if pdfplumber is not None:
        with pdfplumber.open(str(pdf_path)) as pdf:
            for page in pdf.pages:
                image_count += len(page.images or [])
                try:
                    table_count += len(page.find_tables() or [])
                except Exception:
                    pass

    avg_chars = mean(text_chars_per_page) if text_chars_per_page else 0
    if avg_chars < 50:
        route = "scanned"
    elif avg_chars < 300 and image_count > n_pages:
        route = "mixed"
    else:
        route = "text-based"

    risk = "low"
    if image_count > 2 * n_pages or table_count > n_pages:
        risk = "high"
    elif image_count > n_pages or table_count > n_pages / 2:
        risk = "medium"

    return {
        "pdf": str(pdf_path),
        "page_count": n_pages,
        "page_sizes_pt": sizes,
        "avg_chars_per_page": round(avg_chars, 1),
        "image_count": image_count,
        "table_count_estimate": table_count,
        "fonts_seen": sorted(fonts),
        "route": route,
        "layout_risk": risk,
        "ocr_required": route == "scanned",
    }


def to_markdown(a: dict) -> str:
    sizes = {s for s in a["page_sizes_pt"]}
    size_str = ", ".join(f"{w:.0f}x{h:.0f}pt" for (w, h) in sorted(sizes))
    fonts = "\n".join(f"  - {f}" for f in a["fonts_seen"]) or "  - (none detected)"
    return f"""# Document Analysis

- Source: `{a['pdf']}`
- Page count: **{a['page_count']}**
- Page size(s): {size_str}
- Average chars per page: {a['avg_chars_per_page']}
- Image count: {a['image_count']}
- Table count (estimate): {a['table_count_estimate']}
- OCR required: **{'yes' if a['ocr_required'] else 'no'}**
- Layout risk: **{a['layout_risk']}**
- Recommended route: **{a['route']}**

## Fonts seen

{fonts}

## Notes

- The route is a heuristic from text density and image count. Confirm by
  opening 3-5 representative pages before committing.
- If `route == scanned`, plan for OCR + layout reconstruction.
- If `route == mixed`, expect to translate some pages as text and others as
  image overlays.
"""


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--analyze", required=True, type=Path)
    p.add_argument("--out", type=Path, default=Path("work/output/document_analysis.md"))
    p.add_argument("--json", action="store_true", help="also dump raw JSON next to the markdown")
    args = p.parse_args()

    if not args.analyze.exists():
        print(f"not found: {args.analyze}", file=sys.stderr)
        return 1

    result = analyze(args.analyze)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(to_markdown(result), encoding="utf-8")
    if args.json:
        args.out.with_suffix(".json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
