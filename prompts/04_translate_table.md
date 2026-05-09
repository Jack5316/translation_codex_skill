# Stage 5 — Translate Tables

Goal: translate textual content in tables while keeping structure, numbers, and units intact.

PDF tables are often not real structured tables — they are positioned text. Treat them as fragile.

## Inputs

- `work/input/source.pdf`
- `work/intermediate/source.html`
- `work/output/terms.md`
- `work/intermediate/tables.json` (produced by `scripts/extract_tables.py`)

## Output

- `work/translated_assets/tables/` — one file per table (HTML, SVG, or image)
- updated `work/intermediate/tables.json` with translated cell content

## Procedure

1. For each detected table, capture structure: rows, columns, merged cells, headers, units, footnotes, table caption.
2. Choose a representation:
   - **HTML table** (preferred) when the structure is clean and translates well.
   - **SVG / table image** when exact layout is required (small spacing, fixed widths, complex merges).
   - **Positioned text blocks** as fallback only.
3. Translate textual cells.
4. Preserve numbers, formulas, variables, reference IDs, units, row/column alignment, and footnote markers.
5. Translate the table caption.
6. Insert the translated table into `work/intermediate/translated.html` at Stage 6.

## Hard rules

- Translate headers and textual cells.
- Do **not** translate numeric values, formulas, units, or reference IDs (unless `terms.md` says otherwise).
- Keep table width close to the original. For Chinese output, prefer shorter labels to preserve column widths. For English output, expand abbreviated Chinese headers only when space allows.
- Preserve footnote symbols (e.g. `*`, `†`, `a)`) and translate the footnote text below the table.

## Acceptance

- Table structure preserved (row/column count and merged cells).
- All textual cells translated.
- All numerical values unchanged.
- Captions translated.
- No row overflow on the page; if overflow is unavoidable, flag the table.

## Common failures

- Auto-extracted table that mis-merges columns → reconstruct by visual reading.
- Multi-line cells flattened into one line → re-introduce line breaks where readability requires it.
- Units stripped during extraction → re-attach from the source.
