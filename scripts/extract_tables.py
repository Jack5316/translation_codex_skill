#!/usr/bin/env python3
"""Detect tables in a PDF and dump them as JSON for translation.

Usage:
    python extract_tables.py source.pdf --out work/intermediate/tables.json

Each table entry:

    {
      "id": "tbl_p003_001",
      "page": 3,
      "bbox": [x0, y0, x1, y1],
      "rows": [["cell", ...], ...],
      "n_rows": int,
      "n_cols": int,
      "caption": "<best-guess caption text>"
    }

PDF table extraction is fragile. This script uses pdfplumber's heuristics; the
skill must always sanity-check the result by visual inspection before translating.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

try:
    import pdfplumber  # type: ignore
except ImportError:
    print("pdfplumber required: pip install pdfplumber", file=sys.stderr)
    sys.exit(2)


def extract(pdf: Path) -> list[dict]:
    out: list[dict] = []
    with pdfplumber.open(str(pdf)) as doc:
        for page_idx, page in enumerate(doc.pages, start=1):
            try:
                tables = page.find_tables() or []
            except Exception:
                tables = []
            for i, t in enumerate(tables, start=1):
                rows = t.extract() or []
                # cells may be None — normalize to empty strings
                rows = [[(c if c is not None else "") for c in r] for r in rows]
                if not rows:
                    continue
                out.append({
                    "id": f"tbl_p{page_idx:03d}_{i:03d}",
                    "page": page_idx,
                    "bbox": list(t.bbox),
                    "rows": rows,
                    "n_rows": len(rows),
                    "n_cols": max(len(r) for r in rows),
                    "caption": "",
                })
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("pdf", type=Path)
    p.add_argument("--out", type=Path, default=Path("work/intermediate/tables.json"))
    args = p.parse_args()
    if not args.pdf.exists():
        print(f"not found: {args.pdf}", file=sys.stderr)
        return 1
    tables = extract(args.pdf)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(tables, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(tables)} tables → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
