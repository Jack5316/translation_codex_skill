# Stage 2 — Build `terms.md`

Goal: lock terminology before translating any text.

`terms.md` is binding. Every later stage (HTML translation, figure translation, table translation) must consult it.

## Why this stage exists

Translating without a terminology pass produces inconsistent output: the same acronym translated three different ways, product names mangled, units localized when they should not be. Doing this once up front is cheaper than fixing it page-by-page later.

## Procedure

1. Extract candidate terms from:
   - headings and subheadings
   - figure captions
   - table headers and units
   - repeated noun phrases (frequency ≥ 3)
   - any glossary, index, or notation table in the source
   - acronyms (uppercase clusters)
   - equation variable definitions
   - domain-specific phrases (use `domain` input as a hint)
2. Group terms by category: domain term, acronym, proper noun, figure/table label, do-not-translate.
3. Generate bilingual mappings using the target language.
4. Mark any term that must not be translated (URLs, code, file paths, formulas, model names, variables, citation keys).
5. Normalize variants — pick one target translation per source term and stick with it.
6. Flag ambiguous terms instead of guessing. Surface them to the user only if they will appear many times or change meaning materially.

## Output

Write `work/output/terms.md` using the layout in `templates/terms.template.md`. Required sections:

- Translation Direction (source, target, domain, date)
- Rules
- Core Terminology (table)
- Proper Nouns (table)
- Figure/Table Terms (table)
- Do Not Translate (list)
- Ambiguous / Needs Review (list, may be empty)

## Acceptance

- File exists.
- All recurring terms (frequency ≥ 3 in body text) are covered.
- Acronyms are handled consistently (either always expanded on first use or always kept).
- File is short enough to fit in prompt context for later stages (target: under ~400 lines).
- Ambiguous terms are flagged, not guessed.

## Style guidance per direction

- **EN → ZH (Simplified Chinese)**: prefer concise Chinese labels for figure/table cells; keep ISO/IEEE/ASTM standard codes unchanged; expand acronym on first use as `中文名 (ACRONYM)`.
- **ZH → EN**: prefer technical English consistent with the domain; keep Chinese standard codes (e.g. `GB 3095`) unchanged; expand to full English form on first use where helpful.
