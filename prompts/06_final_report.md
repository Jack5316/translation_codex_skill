# Stage 9 — Final Report

Goal: produce a single document that tells the user what was translated, what was preserved, and what still needs human review.

## Inputs

- everything in `work/output/`
- `work/intermediate/`
- `work/translated_assets/`

## Output

- `work/output/translation_report.md` (use `templates/translation_report.template.md`)

## Required sections

1. **Summary** — source file, target file, source/target language, page count, processing route, OCR used, final PDF path.
2. **Terminology** — `terms.md` generated yes/no, number of mapped terms, unresolved/ambiguous terms.
3. **Figures** — total images, translated, reused, flagged. Reference `image_translation_log.md`.
4. **Tables** — total tables, translated, reconstructed, flagged.
5. **Layout QA** — page count diff, page-size diff, missing assets, clipping risks, unresolved issues.
6. **Known Limitations** — every flagged item from earlier stages, plus any decision the user should be aware of (e.g. "page 47 fell back to image overlay").

## Tone

Plain, factual, short. The report is a hand-off, not marketing.

## Helper

`scripts/make_report.py` aggregates `document_analysis.md`, `terms.md`, `image_translation_log.md`, `tables.json`, and `qa_checklist.md` into a draft of the report. Edit the draft for accuracy before finalizing.

## Acceptance

- Every required section present.
- Numbers match the underlying logs (no hand-waved totals).
- Every flag from earlier stages appears under "Known Limitations".
- The user could resume any failed stage from the information in this report.
