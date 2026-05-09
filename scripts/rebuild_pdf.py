#!/usr/bin/env python3
"""Render translated HTML to a PDF that matches the source page geometry.

Usage:
    python rebuild_pdf.py work/intermediate/translated.html \
        --css work/intermediate/source.css \
        --out work/output/translated.pdf \
        --page-size A4

Engine preference: Playwright (Chromium) > WeasyPrint. Chromium honors
absolutely-positioned text and embedded fonts more faithfully.

For Chinese output, ensure a CJK font is available. Defaults try Noto Sans CJK
SC and Source Han Sans SC; pass --font to override.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def render_with_playwright(html: Path, out: Path, page_size: str, extra_css: str | None) -> None:
    from playwright.sync_api import sync_playwright

    css_blob = ""
    if extra_css:
        css_blob = f"<style>{extra_css}</style>"

    # Inline a font fallback so Chrome doesn't render tofu boxes.
    font_css = """
    <style>
      html, body { font-family: 'Noto Sans CJK SC', 'Source Han Sans SC',
                                  'Microsoft YaHei', 'PingFang SC',
                                  'Helvetica Neue', Arial, sans-serif; }
    </style>
    """

    raw = html.read_text(encoding="utf-8")
    if "</head>" in raw:
        raw = raw.replace("</head>", font_css + css_blob + "</head>", 1)
    else:
        raw = font_css + css_blob + raw

    out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content(raw, wait_until="load")
        page.pdf(path=str(out), format=page_size, print_background=True,
                 prefer_css_page_size=True,
                 margin={"top": "0", "bottom": "0", "left": "0", "right": "0"})
        browser.close()


def render_with_weasyprint(html: Path, out: Path, extra_css: Path | None) -> None:
    from weasyprint import HTML, CSS

    out.parent.mkdir(parents=True, exist_ok=True)
    stylesheets = [CSS(filename=str(extra_css))] if extra_css else []
    HTML(filename=str(html)).write_pdf(str(out), stylesheets=stylesheets)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("html", type=Path)
    p.add_argument("--css", type=Path, default=None)
    p.add_argument("--out", type=Path, default=Path("work/output/translated.pdf"))
    p.add_argument("--page-size", default="A4")
    p.add_argument("--engine", choices=["auto", "playwright", "weasyprint"], default="auto")
    args = p.parse_args()

    if not args.html.exists():
        print(f"not found: {args.html}", file=sys.stderr); return 1

    engine = args.engine
    if engine == "auto":
        try:
            import playwright  # noqa: F401
            engine = "playwright"
        except ImportError:
            engine = "weasyprint"

    if engine == "playwright":
        css_text = args.css.read_text(encoding="utf-8") if args.css and args.css.exists() else None
        render_with_playwright(args.html, args.out, args.page_size, css_text)
    else:
        render_with_weasyprint(args.html, args.out, args.css if args.css and args.css.exists() else None)

    print(f"wrote {args.out} (engine={engine})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
