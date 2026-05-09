#!/usr/bin/env python3
"""Translate text nodes in the intermediate HTML, preserving structure.

Usage:
    python translate_html.py work/intermediate/source.html \
        --terms work/output/terms.md \
        --source-lang en --target-lang zh \
        --out work/intermediate/translated.html

Strategy:
- parse with BeautifulSoup (html.parser, no extra deps)
- walk text nodes, skip <script>, <style>, <code>, <pre>, and anything inside
  elements with class "do-not-translate"
- batch text nodes and call the configured translator (Codex CLI by default)
- write the modified tree back

The actual translator is pluggable. Default = call `codex` (the Codex CLI)
once per batch with a strict prompt. Override with `--translator <name>` if a
different pipeline is wired in.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    from bs4 import BeautifulSoup, NavigableString
except ImportError:
    print("beautifulsoup4 required: pip install beautifulsoup4", file=sys.stderr)
    sys.exit(2)


SKIP_PARENTS = {"script", "style", "code", "pre", "kbd", "samp", "var"}
SKIP_CLASSES = {"do-not-translate", "code", "formula", "equation"}
URL_RE = re.compile(r"^\s*(https?://|mailto:|file://|/)")
NUMERIC_RE = re.compile(r"^[\s\d.,:;%+\-±×*/()=\[\]{}]+$")


def should_skip(node: NavigableString) -> bool:
    parent = node.parent
    while parent is not None:
        if getattr(parent, "name", None) in SKIP_PARENTS:
            return True
        cls = parent.get("class") if hasattr(parent, "get") else None
        if cls and any(c in SKIP_CLASSES for c in cls):
            return True
        parent = parent.parent
    text = str(node)
    if not text.strip():
        return True
    if URL_RE.match(text):
        return True
    if NUMERIC_RE.match(text):
        return True
    return False


def collect_nodes(soup: BeautifulSoup) -> list[NavigableString]:
    return [n for n in soup.find_all(string=True) if not should_skip(n)]


def translate_via_codex(batch: list[str], terms_md: str, src: str, tgt: str) -> list[str]:
    """Call the Codex CLI to translate a batch of strings.

    Sends a JSON list, expects a JSON list back. The prompt makes the contract
    explicit so Codex returns exactly N strings in order.
    """
    prompt = f"""You are translating UI/document text from {src} to {tgt}.

Use the following terminology mapping as binding rules. If a source phrase
matches a term, use the listed target translation verbatim.

<terms.md>
{terms_md}
</terms.md>

You will receive a JSON array of strings. Translate each string. Return ONLY a
JSON array of the same length, in the same order, with the translated strings.
Do not translate URLs, file paths, code, equations, variable names, citation
keys, or numbers.

Input:
{json.dumps(batch, ensure_ascii=False)}
"""
    proc = subprocess.run(
        ["codex", "exec", "--quiet", "-"],
        input=prompt,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"codex failed: {proc.stderr}")
    out = proc.stdout.strip()
    # tolerate code fences
    if out.startswith("```"):
        out = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", out)
    result = json.loads(out)
    if len(result) != len(batch):
        raise RuntimeError(f"length mismatch: sent {len(batch)}, got {len(result)}")
    return result


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("html", type=Path)
    p.add_argument("--terms", type=Path, required=True)
    p.add_argument("--source-lang", required=True)
    p.add_argument("--target-lang", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--batch-size", type=int, default=40)
    p.add_argument("--translator", default="codex",
                   help="codex (default) or 'noop' to dry-run the structure pass")
    args = p.parse_args()

    if not args.html.exists():
        print(f"not found: {args.html}", file=sys.stderr); return 1
    if not args.terms.exists():
        print(f"not found: {args.terms}", file=sys.stderr); return 1
    if args.translator == "codex" and shutil.which("codex") is None:
        print("codex CLI not on PATH; pass --translator noop or install codex",
              file=sys.stderr); return 1

    soup = BeautifulSoup(args.html.read_text(encoding="utf-8"), "html.parser")
    terms_md = args.terms.read_text(encoding="utf-8")

    nodes = collect_nodes(soup)
    print(f"text nodes to translate: {len(nodes)}", file=sys.stderr)

    for i in range(0, len(nodes), args.batch_size):
        chunk = nodes[i : i + args.batch_size]
        strings = [str(n) for n in chunk]
        if args.translator == "noop":
            translated = strings
        else:
            translated = translate_via_codex(strings, terms_md, args.source_lang, args.target_lang)
        for n, t in zip(chunk, translated):
            n.replace_with(t)
        print(f"  batch {i//args.batch_size + 1}: {len(chunk)} nodes", file=sys.stderr)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(str(soup), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
