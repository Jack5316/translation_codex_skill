# PDF Document Translation Skill (for Codex CLI)

Translate full PDF documents between English and Simplified Chinese while
preserving the original layout, figures, and tables. Built as a Codex CLI
skill: deterministic stages, checkpointed intermediates, a binary QA gate,
and a hard rule that the final PDF only ships when every check passes.

## What it does

```
source.pdf
  → analyze
  → terms.md
  → PDF → intermediate HTML/CSS
  → extract figures + tables
  → translate figures + tables
  → translate intermediate HTML
  → rebuild PDF
  → layout QA gate (binary)
  → translation_report.md
```

Every stage writes to `work/` and can be re-run independently. Nothing is
deleted between iterations, so you can inspect any layer.

## Why a gate, not a "review"

Translation pipelines drift quietly: a citation gets translated, a number
gets reformatted, a CJK font silently falls back to tofu boxes. The
[QA stage](prompts/05_layout_validation.md) defines **16 binary checks**
(G01–G16) covering page geometry, text coverage, terminology consistency,
numeric/URL/citation preservation, table integrity, font rendering, and HTML
validity. The translated PDF is **not deliverable** until
`qa_gate.json.status == "pass"`. On failure, the agent fixes at the owning
stage, re-runs only what's downstream, and tries again — capped at 5
iterations before escalating.

## Layout

```
.
├── skill.md                      # entry point — pipeline, rules, checkpoints
├── prompts/                      # one prompt per stage
│   ├── 00_analyze_document.md
│   ├── 01_make_terms.md
│   ├── 02_translate_html.md
│   ├── 03_translate_image.md
│   ├── 04_translate_table.md
│   ├── 05_layout_validation.md   # the binary gate
│   └── 06_final_report.md
├── templates/
│   ├── terms.template.md
│   ├── translation_report.template.md
│   ├── qa_checklist.template.md
│   └── DESIGN.md                 # optional review-UI guidance
├── scripts/                      # deterministic helpers
│   ├── extract_pdf.py            # analysis (text-vs-scanned, route)
│   ├── pdf_to_html.py            # PDF → editable HTML/CSS
│   ├── extract_images.py         # embedded image dump
│   ├── extract_tables.py         # table detection → JSON
│   ├── translate_html.py         # text-node translation via Codex CLI
│   ├── rebuild_pdf.py            # HTML → PDF (Playwright | WeasyPrint)
│   ├── compare_layout.py         # the QA gate runner
│   └── make_report.py            # aggregate intermediates → report
├── work/                         # all per-run output (gitignored)
└── requirements.txt
```

## Install

```bash
git clone https://github.com/Jack5316/translation_codex_skill.git
cd translation_codex_skill
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium     # for high-fidelity PDF rebuild
```

Optional but recommended:

- `pdf2htmlEX` for the highest-fidelity PDF→HTML conversion (the script
  falls back to `pdfminer.six` if it's not on PATH).
- A CJK font: Noto Sans CJK SC / Source Han Sans SC. The rebuild script
  inlines a fallback chain so Chinese output won't render as tofu boxes.

## Use it from Codex CLI

Point Codex at this directory as a skill, then ask in plain language:

```
> translate /path/to/whitepaper.pdf to Simplified Chinese,
  domain is engineering, layout_priority strict
```

Codex will follow `skill.md`, emit a checkpoint per stage, run the gate, and
either deliver `work/output/translated.pdf` or report exactly which checks
failed and what it tried.

## Run a single stage by hand

```bash
# Stage 1 — analyze
python scripts/extract_pdf.py --analyze work/input/source.pdf

# Stage 3 — PDF → HTML
python scripts/pdf_to_html.py work/input/source.pdf --out-dir work/intermediate

# Stage 4 — extract images
python scripts/extract_images.py work/input/source.pdf

# Stage 5 — extract tables
python scripts/extract_tables.py work/input/source.pdf

# Stage 6 — translate the HTML
python scripts/translate_html.py work/intermediate/source.html \
    --terms work/output/terms.md \
    --source-lang en --target-lang zh \
    --out work/intermediate/translated.html

# Stage 7 — rebuild PDF
python scripts/rebuild_pdf.py work/intermediate/translated.html \
    --css work/intermediate/source.css \
    --out work/output/translated.pdf

# Stage 8 — gate
python scripts/compare_layout.py \
    work/input/source.pdf work/output/translated.pdf \
    --html work/intermediate/translated.html \
    --terms work/output/terms.md \
    --image-log work/output/image_translation_log.md \
    --source-lang en --target-lang zh
# exit 0 = pass, 1 = fail; writes work/output/qa_gate.json
```

## The binary gate (G01–G16)

| ID  | Check |
|-----|-------|
| G01 | PDF opens |
| G02 | Page count within allowed drift |
| G03 | Page dimensions within ±1pt |
| G04 | No blank pages where source had text |
| G05 | Translated text coverage ≥ 40% per page |
| G06 | Target script present on every body-text page |
| G07 | No ≥30-char runs of source script in body |
| G08 | Every `terms.md` source term replaced by its target |
| G09 | Every `<img src>` resolves on disk |
| G10 | Image log has a status for every extracted image |
| G11 | No `�` / private-use replacement glyphs |
| G12 | No off-canvas / clipped text |
| G13 | Numeric tokens preserved at ≥ 95% of source frequency |
| G14 | URLs and citation keys preserved verbatim |
| G15 | Tables match `n_rows × n_cols` from extraction |
| G16 | HTML validity |

See [prompts/05_layout_validation.md](prompts/05_layout_validation.md) for
the fix-routing table — which stage owns each failure and what to re-run.

## Limits

The minimum viable scope is text-based EN ↔ ZH PDFs. Scanned PDFs (OCR
route), heavy academic equation typesetting, and brochure-style designs are
out of scope for the first pass — add them after the basic pipeline is
stable on your documents.

## License

MIT.
