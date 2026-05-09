# Optional Review UI Design

This skill's job is faithful PDF translation. A review dashboard is **optional** and must never modify the translated document layout.

Use a UI only when the user wants to:

- preview source vs. target side by side
- review and edit `terms.md`
- review figure translations
- review table translations
- track stage progress
- export the final PDF

## Suggested layout

```
review-ui/
  index.html
  src/
    App.tsx
    components/
      PageCompare.tsx       # source vs. target page render
      TermsReview.tsx       # editable terminology table
      FigureReview.tsx      # per-figure approve / reject
      TableReview.tsx       # per-table approve / reject
      QAStatus.tsx          # stage progress
```

## Screens

1. **Source/target page preview** — synced scroll, page-by-page.
2. **Terms review** — editable table backed by `work/output/terms.md`.
3. **Figure review** — original vs. translated thumbnails, approve / flag.
4. **Table review** — original vs. translated, approve / flag.
5. **Final QA checklist** — derived from `qa_checklist.md`.
6. **Export** — produces `translated.pdf`.

## Design rule

Inspiration from polished design systems is welcome (e.g. `awesome-design-md` tokens), but the UI must never restyle the translated document. The translated PDF's layout is owned by the PDF rebuild stage, not the UI.
