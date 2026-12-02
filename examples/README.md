# Examples

These fixtures demonstrate how to invoke and exchange data with the skills.
They are not claims about a real product and are not production accessibility
or usability evidence.

- `full-audit-request.md` — representative end-to-end request.
- `content-inventory.json` — grounded content contract.
- `visual-budget.json` — complexity-budget contract with deliberate overages.
- `manual-agent-integration.md` — minimal integration for clients without native
  Agent Skills discovery.
- `token-proposal-guided.en.json`, `token-proposal-guided.ja.json` — English and
  Japanese copies of the Korean guided token proposal in
  `skills/review-visuals/assets/token-proposal-guided-example.json`, showing how
  each answer is traced to the tokens it shaped.
- `token-proposal-showcase.en.json`, `token-proposal-showcase.ko.json`,
  `token-proposal-showcase.ja.json` — one new-system proposal on a neutral base
  theme, with the same tokens and text written in each language. Its color
  roles use common surface-and-text names (`background` and `foreground`,
  `card`, `primary`, and so on), so the CSS export drops into component
  libraries that read those names. The base theme's values stay verbatim as
  observed primitives; an example blue ramp and common type, spacing, and
  breakpoint defaults are design hypotheses. Every text pair and the focus ring
  are checked in light and dark, and each typeface is shown on four poster
  surfaces. Two light mappings that miss their contrast minimum are remapped
  and listed as open decisions. The token proposal screenshots in the READMEs
  (`.github/assets/showcase/token-proposal-*.png`) are rendered from these three
  files with `render_token_proposal.py`.

A complete flow map store, with runs recorded by a real browser and a before
and after to compare, lives in
[`evals/fixtures/flow-app/`](../evals/fixtures/flow-app/README.md). The flow
map screenshots in the READMEs are rendered from its `before/` store with
`render_flow.py`.

Canonical schemas and richer examples remain inside each skill's `assets/`
directory so the skill can be distributed independently.
