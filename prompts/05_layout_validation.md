# Stage 8 — Layout QA (Binary Gate)

This stage is the delivery gate. The translated PDF ships **only** when every
binary check below passes. If any fails, fix it and re-run this stage. Hard
cap: 5 iterations, then escalate to the user with the remaining failures.

The point is to make "ship" a function of objective signals — not vibes.

## Inputs

- `work/input/source.pdf`
- `work/output/translated.pdf`
- `work/intermediate/translated.html`
- `work/intermediate/source.html`
- `work/output/terms.md`
- `work/output/image_translation_log.md`

## Run the gate

```
python scripts/compare_layout.py work/input/source.pdf work/output/translated.pdf \
    --html work/intermediate/translated.html \
    --source-html work/intermediate/source.html \
    --terms work/output/terms.md \
    --image-log work/output/image_translation_log.md \
    --source-lang <en|zh> --target-lang <zh|en> \
    --gate work/output/qa_gate.json \
    --report work/output/qa_checklist.md
```

Exit code is `0` if all checks pass, `1` if any fail. `qa_gate.json` always
contains the structured result.

## Binary checks (all must pass to ship)

Each check is pass/fail. There is no "warning" or "soft fail."

| ID    | Check | Pass condition |
|-------|-------|----------------|
| G01   | PDF opens | `translated.pdf` parses without error |
| G02   | Page count | `|src_pages − tgt_pages| ≤ allowed_drift` (default 0; for EN→ZH allow ≤2 if `layout_priority=readable`) |
| G03   | Page dimensions | every page within ±1pt of source dimensions |
| G04   | All pages rendered | no page is blank unless source page was blank |
| G05   | Text coverage | each page's translated text length ≥ 40% of source text length (excluding image-overlay pages) |
| G06   | Target script present | every page that had body text in source has target-language script in translated output (CJK chars for `→zh`, Latin words for `→en`) |
| G07   | No untranslated leftover | no page contains a contiguous run of ≥ 30 source-language characters in body text (excluding terms in `Do Not Translate`) |
| G08   | Terminology consistency | every term in `terms.md` Core Terminology appears in target form, never source form, in translated HTML |
| G09   | Asset references resolve | every `<img src>` in translated HTML points to an existing file |
| G10   | Image log complete | every extracted image has a row in `image_translation_log.md` with status `done`, `skipped`, or `flagged` |
| G11   | No tofu glyphs | no Unicode replacement char `�`, no PDF "missing glyph" markers in the rendered text layer |
| G12   | No clipped text | no text run extends outside its page mediabox |
| G13   | Number / unit preservation | numeric tokens (digits, %, units like mg/L, °C) appear in the translated PDF at ≥ 95% of the source frequency |
| G14   | URL / citation preservation | every URL and every citation key (`[12]`, `(Smith, 2020)`, `Eq. 3`) in source appears verbatim in target |
| G15   | Table integrity | for each table in `tables.json`, the translated copy has the same `n_rows × n_cols` |
| G16   | HTML validity | translated HTML parses without errors |

`qa_gate.json` schema:

```json
{
  "status": "pass" | "fail",
  "iteration": 1,
  "checks": [
    {"id": "G01", "name": "PDF opens", "passed": true,  "evidence": "..."},
    {"id": "G05", "name": "Text coverage", "passed": false,
     "evidence": "page 7: 412 src chars → 98 tgt chars (24%)"}
  ],
  "failures": ["G05", "G07"]
}
```

## Fix routing

When a check fails, fix at the **earliest** stage that owns the issue. Re-running
only that stage (and stages downstream of it) is faster and avoids re-doing
work that already passed.

| Failed check | Owning stage | Action |
|---|---|---|
| G01, G11, G12 | Stage 7 (rebuild) | Switch render engine (Playwright ↔ WeasyPrint), embed CJK font, increase page bleed, or fall back to image-overlay rendering for the offending page |
| G02, G03, G04 | Stage 7 (rebuild) | Force `prefer_css_page_size`, fix page-size CSS, check for runaway page breaks |
| G05, G06 | Stage 6 (HTML translate) | Re-translate the affected page; check that text nodes weren't skipped |
| G07 | Stage 6 (HTML translate) | Re-run translation on the offending span; verify the source-language detection isn't catching a do-not-translate term |
| G08 | Stage 2 (terms) + Stage 6 | Update `terms.md` if a variant exists; re-translate to apply consistently |
| G09 | Stage 6 | Fix the asset path; re-emit translated HTML |
| G10 | Stage 4 (figures) | Add the missing rows; translate or explicitly skip |
| G13 | Stage 6 | Numbers were translated/dropped — restore from source |
| G14 | Stage 6 | Citations / URLs got translated — restore verbatim from source |
| G15 | Stage 5 (tables) | Re-extract the table; translate cell-by-cell preserving structure |
| G16 | Stage 6 | Fix broken tags introduced by translation; the structure-preserving translator should not produce these |

## Iteration loop

```
for iteration in 1..5:
    run gate
    if pass: break
    for failure in failures:
        apply fix per the routing table
    re-run only affected downstream stages
if not pass after 5: escalate to user with qa_gate.json
```

Record each iteration's `qa_gate.json` as `qa_gate_iter<N>.json` so the user
can see what changed across attempts.

## Manual spot checks (before final delivery)

After the gate passes, do one quick visual scan — automated checks catch a lot
but not everything:

- title page
- table of contents
- first page of each major section
- the most table-heavy page
- the most figure-heavy page
- references page
- pages with narrow columns
- pages with long captions

If a manual check finds a real defect, add a new binary check to this file so
it can't regress. The check list is meant to grow with experience.

## Output

- `work/output/qa_gate.json` — machine-readable gate result
- `work/output/qa_checklist.md` — human-readable per-page table (template: `templates/qa_checklist.template.md`)
- `work/output/qa_gate_iter<N>.json` — one per iteration

## Acceptance

- `qa_gate.json.status == "pass"` before Stage 9 runs.
- Every check listed in `qa_gate.json.checks` with explicit `passed` and `evidence`.
- If escalating to the user, `qa_gate.json` contains the most recent iteration's results.
