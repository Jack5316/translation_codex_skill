#!/usr/bin/env python3
"""Extract embedded images from a PDF.

Usage:
    python extract_images.py source.pdf --out-dir work/extracted/images

Names each image `fig_p{page:03d}_{idx:03d}.{ext}` so downstream stages can
correlate by filename.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    print("PyMuPDF required: pip install pymupdf", file=sys.stderr)
    sys.exit(2)


def extract(pdf: Path, out_dir: Path) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf))
    written = 0
    for page_idx, page in enumerate(doc, start=1):
        for i, img in enumerate(page.get_images(full=True), start=1):
            xref = img[0]
            base = doc.extract_image(xref)
            ext = base["ext"]
            data = base["image"]
            path = out_dir / f"fig_p{page_idx:03d}_{i:03d}.{ext}"
            path.write_bytes(data)
            written += 1
    return written


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("pdf", type=Path)
    p.add_argument("--out-dir", type=Path, default=Path("work/extracted/images"))
    args = p.parse_args()
    if not args.pdf.exists():
        print(f"not found: {args.pdf}", file=sys.stderr)
        return 1
    n = extract(args.pdf, args.out_dir)
    print(f"extracted {n} images → {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
