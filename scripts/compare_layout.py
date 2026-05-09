#!/usr/bin/env python3
"""Layout QA gate. Runs binary checks G01..G16. Exit 0 = pass, 1 = fail.

Usage:
    python compare_layout.py source.pdf translated.pdf \
        --html work/intermediate/translated.html \
        --source-html work/intermediate/source.html \
        --terms work/output/terms.md \
        --image-log work/output/image_translation_log.md \
        --source-lang en --target-lang zh \
        --gate work/output/qa_gate.json \
        --report work/output/qa_checklist.md \
        [--iteration 1] [--page-drift 0]

The gate is the delivery contract. Do not edit qa_gate.json by hand.
See prompts/05_layout_validation.md for the check definitions and fix routing.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    print("pypdf required: pip install pypdf", file=sys.stderr)
    sys.exit(2)

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None  # G16 then degrades to a parse-attempt only


CJK_RE = re.compile(r"[㐀-鿿]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]{3,}")
NUMERIC_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|°[CF]|mg/?L|kg|m/s|ppm|µm|μm|km|cm|mm|s|h)?")
URL_RE = re.compile(r"https?://[^\s)>\]]+")
CITATION_RE = re.compile(r"\[\d{1,3}(?:[-,\s]\d{1,3})*\]|\([A-Z][A-Za-z\-]+(?:\s+et\s+al\.?)?,\s*\d{4}[a-z]?\)")
PUA_TOFU_RE = re.compile(r"[�-]")  # replacement char + private-use


def page_text(reader: PdfReader, idx: int) -> str:
    try:
        return reader.pages[idx].extract_text() or ""
    except Exception:
        return ""


def add(checks, cid, name, passed, evidence=""):
    checks.append({"id": cid, "name": name, "passed": bool(passed), "evidence": evidence})


def run_gate(args) -> dict:
    checks: list[dict] = []

    # G01 PDF opens
    try:
        s = PdfReader(str(args.source))
        t = PdfReader(str(args.translated))
        add(checks, "G01", "PDF opens", True, f"{len(t.pages)} pages")
    except Exception as e:
        add(checks, "G01", "PDF opens", False, repr(e))
        return {"status": "fail", "iteration": args.iteration, "checks": checks,
                "failures": ["G01"]}

    src_n, tgt_n = len(s.pages), len(t.pages)

    # G02 page count
    drift = abs(src_n - tgt_n)
    add(checks, "G02", "Page count",
        drift <= args.page_drift,
        f"src={src_n} tgt={tgt_n} drift={drift} allowed={args.page_drift}")

    # G03 page dimensions (per page, ±1pt)
    dim_fail = []
    for i in range(min(src_n, tgt_n)):
        sb, tb = s.pages[i].mediabox, t.pages[i].mediabox
        if abs(float(sb.width) - float(tb.width)) > 1 or abs(float(sb.height) - float(tb.height)) > 1:
            dim_fail.append(i + 1)
    add(checks, "G03", "Page dimensions", not dim_fail,
        "ok" if not dim_fail else f"mismatched pages: {dim_fail[:10]}")

    # Pre-collect text
    src_texts = [page_text(s, i) for i in range(src_n)]
    tgt_texts = [page_text(t, i) for i in range(tgt_n)]

    # G04 all pages rendered (no blank page where source had text)
    blank_fail = []
    for i in range(min(src_n, tgt_n)):
        if src_texts[i].strip() and not tgt_texts[i].strip():
            blank_fail.append(i + 1)
    add(checks, "G04", "All pages rendered", not blank_fail,
        "ok" if not blank_fail else f"blank pages: {blank_fail[:10]}")

    # G05 text coverage ≥ 40%
    cov_fail = []
    for i in range(min(src_n, tgt_n)):
        sc, tc = len(src_texts[i]), len(tgt_texts[i])
        if sc > 100 and tc < 0.4 * sc:
            cov_fail.append((i + 1, sc, tc))
    add(checks, "G05", "Text coverage ≥ 40%", not cov_fail,
        "ok" if not cov_fail else "; ".join(f"p{p}: {tc}/{sc}" for p, sc, tc in cov_fail[:5]))

    # G06 target script present where source had body text
    script_fail = []
    want_cjk = args.target_lang.startswith("zh")
    for i in range(min(src_n, tgt_n)):
        if len(src_texts[i]) < 80:
            continue
        ok = bool(CJK_RE.search(tgt_texts[i])) if want_cjk else bool(LATIN_WORD_RE.search(tgt_texts[i]))
        if not ok:
            script_fail.append(i + 1)
    add(checks, "G06", f"Target script present ({args.target_lang})", not script_fail,
        "ok" if not script_fail else f"missing on pages: {script_fail[:10]}")

    # G07 no untranslated leftover (≥30 source-script chars in body)
    do_not_translate = load_do_not_translate(args.terms) if args.terms and args.terms.exists() else set()
    leftover_fail = []
    src_script_re = re.compile(r"[A-Za-z]{30,}") if args.source_lang.startswith("en") else re.compile(r"[㐀-鿿]{30,}")
    for i, txt in enumerate(tgt_texts, start=1):
        cleaned = txt
        for term in do_not_translate:
            cleaned = cleaned.replace(term, "")
        if src_script_re.search(cleaned):
            leftover_fail.append(i)
    add(checks, "G07", "No untranslated leftover", not leftover_fail,
        "ok" if not leftover_fail else f"pages with leftover source script: {leftover_fail[:10]}")

    # G08 terminology consistency
    term_pairs = load_terms(args.terms) if args.terms and args.terms.exists() else []
    full_tgt = "\n".join(tgt_texts)
    term_fail = []
    for src_term, tgt_term in term_pairs:
        if not src_term or not tgt_term or src_term == tgt_term:
            continue
        # source term appears in target → inconsistent
        if re.search(r"\b" + re.escape(src_term) + r"\b", full_tgt):
            term_fail.append(src_term)
    add(checks, "G08", "Terminology consistency", not term_fail,
        "ok" if not term_fail else f"source term leaked: {term_fail[:10]}")

    # G09 asset references resolve
    html_path = args.html
    asset_fail = []
    if html_path and html_path.exists():
        soup = parse_html(html_path)
        if soup is not None:
            base = html_path.parent
            for img in soup.find_all("img"):
                src_attr = img.get("src", "")
                if not src_attr or src_attr.startswith(("http://", "https://", "data:")):
                    continue
                if not (base / src_attr).resolve().exists():
                    asset_fail.append(src_attr)
    add(checks, "G09", "Asset references resolve", not asset_fail,
        "ok" if not asset_fail else f"missing: {asset_fail[:5]}")

    # G10 image log complete
    log_fail = ""
    if args.image_log and args.image_log.exists():
        log = args.image_log.read_text(encoding="utf-8")
        rows = [l for l in log.splitlines()
                if l.strip().startswith("|") and not set(l) <= set("|-: ")
                and not re.match(r"^\|\s*Image ID", l, re.IGNORECASE)]
        bad = [r for r in rows if not re.search(r"\b(done|skipped|flagged)\b", r, re.IGNORECASE)]
        log_fail = "" if not bad else f"{len(bad)} rows missing status"
    add(checks, "G10", "Image log complete", not log_fail, log_fail or "ok")

    # G11 no tofu glyphs
    tofu_fail = []
    for i, txt in enumerate(tgt_texts, start=1):
        if PUA_TOFU_RE.search(txt):
            tofu_fail.append(i)
    add(checks, "G11", "No tofu / replacement glyphs", not tofu_fail,
        "ok" if not tofu_fail else f"pages: {tofu_fail[:10]}")

    # G12 no clipped text — heuristic: extract_text returns content for every
    # text run on the page. We approximate by checking that no page lost > 95%
    # of its source content (likely clipped or off-canvas).
    clip_fail = []
    for i in range(min(src_n, tgt_n)):
        sc, tc = len(src_texts[i]), len(tgt_texts[i])
        if sc > 200 and tc < 0.05 * sc:
            clip_fail.append(i + 1)
    add(checks, "G12", "No clipped / off-canvas text", not clip_fail,
        "ok" if not clip_fail else f"pages: {clip_fail[:10]}")

    # G13 number / unit preservation ≥ 95%
    src_nums = NUMERIC_TOKEN_RE.findall("\n".join(src_texts))
    tgt_nums = NUMERIC_TOKEN_RE.findall(full_tgt)
    ratio = (len(tgt_nums) / len(src_nums)) if src_nums else 1.0
    add(checks, "G13", "Numeric token preservation ≥ 95%",
        ratio >= 0.95,
        f"src={len(src_nums)} tgt={len(tgt_nums)} ratio={ratio:.2%}")

    # G14 URL / citation preservation
    src_urls = set(URL_RE.findall("\n".join(src_texts)))
    tgt_urls = set(URL_RE.findall(full_tgt))
    src_cites = set(CITATION_RE.findall("\n".join(src_texts)))
    tgt_cites = set(CITATION_RE.findall(full_tgt))
    missing_urls = src_urls - tgt_urls
    missing_cites = src_cites - tgt_cites
    add(checks, "G14", "URLs and citations preserved",
        not missing_urls and not missing_cites,
        f"missing urls={list(missing_urls)[:5]} missing cites={list(missing_cites)[:5]}")

    # G15 table integrity
    tables_path = Path("work/intermediate/tables.json")
    table_fail = []
    if tables_path.exists() and html_path and html_path.exists():
        tables = json.loads(tables_path.read_text(encoding="utf-8"))
        soup = parse_html(html_path)
        rendered = soup.find_all("table") if soup else []
        for ti, t in enumerate(tables):
            if ti >= len(rendered):
                table_fail.append(f"{t['id']}: missing in HTML")
                continue
            rows = rendered[ti].find_all("tr")
            n_rows = len(rows)
            n_cols = max((len(r.find_all(["td", "th"])) for r in rows), default=0)
            if n_rows != t["n_rows"] or n_cols != t["n_cols"]:
                table_fail.append(f"{t['id']}: src {t['n_rows']}x{t['n_cols']} → tgt {n_rows}x{n_cols}")
    add(checks, "G15", "Table integrity", not table_fail,
        "ok" if not table_fail else "; ".join(table_fail[:5]))

    # G16 HTML validity
    html_ok = True
    html_evidence = "ok"
    if html_path and html_path.exists():
        try:
            if BeautifulSoup is not None:
                soup = BeautifulSoup(html_path.read_text(encoding="utf-8"), "html.parser")
                # crude: every opened tag we care about should have matched in soup
                for tag in ("html", "body"):
                    if not soup.find(tag):
                        html_ok = False
                        html_evidence = f"missing <{tag}>"
                        break
            else:
                html_path.read_text(encoding="utf-8")
        except Exception as e:
            html_ok = False
            html_evidence = repr(e)
    add(checks, "G16", "HTML validity", html_ok, html_evidence)

    failures = [c["id"] for c in checks if not c["passed"]]
    return {
        "status": "pass" if not failures else "fail",
        "iteration": args.iteration,
        "checks": checks,
        "failures": failures,
    }


def parse_html(path: Path):
    if BeautifulSoup is None:
        return None
    return BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")


def load_do_not_translate(terms_md: Path) -> set[str]:
    text = terms_md.read_text(encoding="utf-8")
    out: set[str] = set()
    in_section = False
    for line in text.splitlines():
        if line.strip().lower().startswith("## do not translate"):
            in_section = True
            continue
        if in_section and line.startswith("## "):
            break
        if in_section and line.strip().startswith("-"):
            out.add(line.strip()[1:].strip())
    return out


def load_terms(terms_md: Path) -> list[tuple[str, str]]:
    """Read source→target pairs from the | Source | Target | tables."""
    out: list[tuple[str, str]] = []
    for line in terms_md.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 2:
            continue
        if cells[0].lower() in {"source", "source term"}:
            continue
        out.append((cells[0], cells[1]))
    return out


def to_markdown(gate: dict) -> str:
    lines = [f"# Layout QA — {gate['status'].upper()} (iteration {gate['iteration']})", ""]
    lines.append("| ID | Check | Result | Evidence |")
    lines.append("|----|-------|:------:|----------|")
    for c in gate["checks"]:
        mark = "✅" if c["passed"] else "❌"
        ev = c["evidence"].replace("|", "\\|")
        lines.append(f"| {c['id']} | {c['name']} | {mark} | {ev} |")
    if gate["failures"]:
        lines += ["", "## Failures", ""]
        lines += [f"- {x}" for x in gate["failures"]]
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("translated", type=Path)
    p.add_argument("--html", type=Path)
    p.add_argument("--source-html", type=Path)
    p.add_argument("--terms", type=Path)
    p.add_argument("--image-log", type=Path)
    p.add_argument("--source-lang", default="en")
    p.add_argument("--target-lang", default="zh")
    p.add_argument("--gate", type=Path, default=Path("work/output/qa_gate.json"))
    p.add_argument("--report", type=Path, default=Path("work/output/qa_checklist.md"))
    p.add_argument("--iteration", type=int, default=1)
    p.add_argument("--page-drift", type=int, default=0,
                   help="allowed |src_pages - tgt_pages|")
    args = p.parse_args()

    for f in (args.source, args.translated):
        if not f.exists():
            print(f"not found: {f}", file=sys.stderr)
            return 2

    gate = run_gate(args)
    args.gate.parent.mkdir(parents=True, exist_ok=True)
    args.gate.write_text(json.dumps(gate, ensure_ascii=False, indent=2), encoding="utf-8")
    iter_path = args.gate.with_name(f"qa_gate_iter{args.iteration}.json")
    iter_path.write_text(json.dumps(gate, ensure_ascii=False, indent=2), encoding="utf-8")
    args.report.write_text(to_markdown(gate), encoding="utf-8")

    print(f"gate: {gate['status']}  failures: {gate['failures']}")
    print(f"  → {args.gate}")
    print(f"  → {args.report}")
    return 0 if gate["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
