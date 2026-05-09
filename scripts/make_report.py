#!/usr/bin/env python3
"""Aggregate intermediate artifacts into a draft translation_report.md.

Usage:
    python make_report.py --work-dir work --out work/output/translation_report.md

Reads, when present:
    work/output/document_analysis.md
    work/output/terms.md
    work/output/image_translation_log.md
    work/intermediate/tables.json
    work/output/qa_checklist.md

The model should review the draft and edit for accuracy before finalizing.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def read(p: Path) -> str | None:
    return p.read_text(encoding="utf-8") if p.exists() else None


def count_terms(terms_md: str) -> int:
    # Crude: count rows in the Core Terminology / Proper Nouns / Figure-Table
    # tables — anything starting with `|` and containing `|` that isn't a header
    # or separator.
    n = 0
    for line in terms_md.splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        if re.match(r"^\|\s*Source", line, re.IGNORECASE):
            continue
        n += 1
    return n


def count_image_log(log_md: str) -> dict:
    rows = [l for l in log_md.splitlines()
            if l.strip().startswith("|") and not set(l) <= set("|-: ")
            and not re.match(r"^\|\s*Image ID", l, re.IGNORECASE)]
    total = len(rows)
    done = sum(1 for r in rows if "done" in r.lower())
    skipped = sum(1 for r in rows if "skipped" in r.lower())
    flagged = sum(1 for r in rows if "flag" in r.lower())
    return {"total": total, "done": done, "skipped": skipped, "flagged": flagged}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--work-dir", type=Path, default=Path("work"))
    p.add_argument("--out", type=Path, default=Path("work/output/translation_report.md"))
    args = p.parse_args()

    w = args.work_dir
    analysis = read(w / "output" / "document_analysis.md")
    terms = read(w / "output" / "terms.md")
    img_log = read(w / "output" / "image_translation_log.md")
    qa = read(w / "output" / "qa_checklist.md")
    tables_json = w / "intermediate" / "tables.json"
    tables = json.loads(tables_json.read_text(encoding="utf-8")) if tables_json.exists() else []

    n_terms = count_terms(terms) if terms else 0
    img_stats = count_image_log(img_log) if img_log else {"total": 0, "done": 0, "skipped": 0, "flagged": 0}

    lines = [
        "# Translation Report",
        "",
        "## Summary",
        "",
        "- Source file: `work/input/source.pdf`",
        "- Target file: `work/output/translated.pdf`",
        "- Source language: <fill>",
        "- Target language: <fill>",
        "- Page count: <fill from document_analysis.md>",
        "- Processing route: <fill from document_analysis.md>",
        "- OCR used: <fill>",
        "- Final PDF: `work/output/translated.pdf`",
        "",
        "## Terminology",
        "",
        f"- terms.md generated: {'yes' if terms else 'no'}",
        f"- Mapped terms: {n_terms}",
        "- Unresolved / ambiguous terms: <fill from terms.md 'Ambiguous / Needs Review'>",
        "",
        "## Figures",
        "",
        f"- Total images: {img_stats['total']}",
        f"- Translated: {img_stats['done']}",
        f"- Reused: {img_stats['skipped']}",
        f"- Flagged: {img_stats['flagged']}",
        "",
        "## Tables",
        "",
        f"- Total tables: {len(tables)}",
        "- Translated: <fill>",
        "- Reconstructed manually: <fill>",
        "- Flagged: <fill>",
        "",
        "## Layout QA",
        "",
        "- See `qa_checklist.md` for the per-page table.",
        "",
        "## Known Limitations",
        "",
        "- <fill: every flagged figure, table, or page>",
        "",
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote draft → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
