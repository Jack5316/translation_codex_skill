# Stage 6 — Translate Intermediate HTML

Goal: translate the editable text layer while preserving HTML structure and CSS layout.

## Inputs

- `work/intermediate/source.html`
- `work/intermediate/source.css`
- `work/output/terms.md` (binding)
- translated figure/table assets in `work/translated_assets/`

## Output

- `work/intermediate/translated.html`
- `work/intermediate/translated.css` (often unchanged; only edit if layout requires it)

## Hard rules

1. Preserve every HTML tag, attribute, `data-*` value, `id`, `class`, and inline style.
2. Preserve `<section class="page">` page boundaries and ordering.
3. Translate **only** human-readable text nodes.
4. Do not translate: URLs, file paths, code, equations, variable names, citation keys, element IDs, CSS classes, JavaScript, numeric values, units (unless localization is explicitly required).
5. Apply `terms.md` consistently. If a string in the document maps to a term in `terms.md`, use that mapping verbatim.
6. Keep translated text length compatible with the original layout. For tight boxes (figure labels, table headers, captions), prefer shorter target wording.

## Recommended prompt skeleton

```
You are translating an intermediate HTML document from {source_language} to {target_language}.

Use terms.md as binding terminology.
Preserve all HTML tags, attributes, class names, ids, data attributes, CSS references,
image paths, links, and page structure.
Translate only visible natural-language text.
Do not translate formulas, code, URLs, filenames, variables, citations, or numbers.
Keep translated text concise where the original layout is tight.
Return valid HTML only.
```

## Style guidance

- Body paragraphs: translate normally.
- Headings: layout-aware brevity.
- Figure labels and table headers: prefer the shortest accurate term from `terms.md`.
- Captions: full sentences but no padding.
- References / citations: numbers and keys unchanged; translate only surrounding language ("see Figure 3" → "见图 3").
- Units and symbols: unchanged unless `terms.md` specifies otherwise.
- For Chinese output: Simplified Chinese, full-width punctuation in body text, half-width inside tables/figure labels for compactness.
- For English output: clear technical English, sentence case for headings unless the source uses title case.

## Replacing assets

After translation, point the translated HTML's `<img src="...">` and table placeholders at the translated assets:

- `work/extracted/images/foo.png` → `work/translated_assets/images/foo.png` (if a translated version exists)
- table placeholders → translated HTML/SVG from `work/translated_assets/tables/`

If a figure has no text, leave the original src in place. The image translation log records which assets were translated vs. reused.

## Acceptance

- Translated HTML opens locally in a browser.
- HTML is valid (no broken tags).
- Page structure preserved (same number of `<section class="page">` elements).
- No broken asset paths.
- Terminology is consistent across the document.
- No untranslated visible body text (except items explicitly marked do-not-translate).

## Helper

Use `scripts/translate_html.py` to walk the source HTML, send each text node through translation with `terms.md` as context, and write the translated HTML. The script preserves attributes and tags by construction.
