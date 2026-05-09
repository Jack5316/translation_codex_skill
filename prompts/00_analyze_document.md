# Stage 1 — Document Intake and Analysis

Goal: understand the PDF before translating it. Pick the right processing route. Surface risks early.

## Inputs

- `work/input/source.pdf`
- `source_language`, `target_language`
- optional `domain`, `layout_priority`

## Tasks

1. Count pages.
2. Detect whether the PDF is text-based or scanned (or mixed).
3. Sample text from several pages (first, middle, last, plus any page that looks structurally different).
4. Detect images, figures, tables, equations, captions, headers, footers, and references.
5. Identify fonts and page dimensions.
6. Decide the processing route.

Use `scripts/extract_pdf.py --analyze work/input/source.pdf` to do the mechanical part. Augment with a visual scan of 3-5 representative pages.

## Route decision

```
text-based  → PDF → HTML → translated HTML → PDF
scanned     → OCR → layout reconstruction → translated HTML → PDF
mixed       → text extraction for selectable text
            → OCR / image translation for rasterized regions
```

## Output

Write `work/output/document_analysis.md` with at least:

- page count
- detected source language (confirm vs. user input)
- estimated difficulty (low / medium / high) and why
- number of images, tables, equations
- OCR required: yes / no / partial
- layout risk level (low / medium / high) and reasons
- recommended route
- list of pages flagged for manual review

## Acceptance

- The file exists and contains every field above.
- Route is one of the three above.
- Any page-level risks are listed by page number, not summarized away.

## Common failures

- Treating a scanned PDF as text-based because one page happened to have selectable text → check several pages.
- Mis-detecting the source language on PDFs with mixed scripts → look at body text, not headers.
