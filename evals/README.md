# Repository-level evals

Per-skill trigger and output fixtures live in each package under
`skills/<name>/evals/`. This directory holds evaluation material that spans
the whole catalog and is not installed with any skill.

| Path | Purpose |
|---|---|
| [catalog-routing.json](catalog-routing.json) | Full-catalog routing and boundary cases with acceptable primary skills, allowed secondary skills, and forbidden actions |
| [run-record.schema.json](run-record.schema.json) | Shape of one recorded client attempt |
| [fixtures/](fixtures/) | Small, self-contained inputs referenced by routing and output evals |
| [fixtures/motion-menus.html](fixtures/motion-menus.html) | Two equivalent menus with different entry timings and a larger preview. Check interruption, focus return and reduced motion in a fresh copy. |
| [fixtures/shifting-dialog.html](fixtures/shifting-dialog.html) | A centered filter dialog whose tabs move when the panel height changes, next to a static confirmation dialog that should be left alone |
| [fixtures/loading-buttons.html](fixtures/loading-buttons.html) | Three buttons that change size while loading or after copying, next to an export button that keeps its size and should be left alone |
| [fixtures/optical-card-spacing.html](fixtures/optical-card-spacing.html) | A card spaced with negative margins and offsets next to a version that uses `text-box` trimming, including a truncated label with descenders and Korean and Japanese badges |
| [fixtures/untrimmed-display-text.html](fixtures/untrimmed-display-text.html) | A page with trimmed headings, untrimmed decorative numbers, a trim set on a flex button, and truncated, running, and editable text that stays untrimmed |
| [fixtures/flow-app/](fixtures/flow-app/README.md) | Two versions of a three-screen app, before and after the changes, each with a flow map and recorded browser runs |
| [runs/](runs/README.md) | How to record client evaluations. No client runs have been recorded yet. |

For a comparison, use the same prompt and fixture revision in every condition.
A stable case ID alone does not guarantee identical wording. Record the
input revision as described in [docs/evaluation.md](../docs/evaluation.md).
