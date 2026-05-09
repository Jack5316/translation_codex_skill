# Stage 4 — Translate Figures and Images

Goal: translate text inside figures and images while preserving visual style.

## Inputs

- `work/extracted/images/`
- `work/output/terms.md`
- `work/input/source.pdf` (for visual reference when an extracted image lost context)

## Output

- `work/translated_assets/images/` — translated images, same filenames, same aspect ratio
- `work/output/image_translation_log.md` — per-image record

## Procedure (per image)

1. Build an asset record: image id, page number, original path, caption (if available), detected text, target translation, output path, status.
2. Decide the action:
   - **No text** → reuse original. Status `skipped`.
   - **Pure photo with watermark only** → reuse original unless watermark must be translated. Status `skipped` or `translated`.
   - **Diagram / chart with labels** → redraw labels in target language, keep style.
   - **Screenshot of UI** → if text is small but legible, redraw labels; if illegible, flag.
   - **Dense scientific figure** → prefer a clean redraw over patching unreadable text.
3. Use terminology from `terms.md` for every label.
4. Save with the same filename and aspect ratio as the original.

## Hard rules

- Do not invent data.
- Do not change chart values, axis ranges, or legend ordering.
- Do not simplify technical diagrams unless required for readability.
- Preserve arrows, axes, legends, callouts.
- If text is too small or blurry to translate accurately, flag the image and keep the original.

## Log format

Append one row per image to `work/output/image_translation_log.md`:

```md
| Image ID | Page | Type | Source Text Found | Output | Status | Notes |
|---|---:|---|---|---|---|---|
| fig_p003_001 | 3 | diagram | yes | translated_assets/images/fig_p003_001.png | done | labels redrawn |
| fig_p007_002 | 7 | photo  | no  | original reused                              | skipped | no text |
| fig_p012_003 | 12| screenshot | partial | original kept                            | flagged | UI text below 6pt, illegible |
```

## Acceptance

- Every image with visible text is translated or explicitly flagged.
- Every image without text is reused or listed as skipped.
- Translated images keep original dimensions / aspect ratio.
- All replacements are referenced by translated HTML.

## When to ask the user

Ask only when an image is central to meaning (e.g. a workflow diagram on the cover page) and you cannot read it confidently. Otherwise flag and continue.
